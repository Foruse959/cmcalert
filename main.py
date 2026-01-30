"""
Crypto Market Intelligence Agent - Main Execution Loop

This is the main entry point that orchestrates the entire agent:
1. Fetch market data from FREE APIs (CoinPaprika, CoinGecko)
2. Update narrative mappings
3. Recalculate rankings per narrative
4. Detect alert conditions
5. Send Telegram alerts
6. Save snapshots for history
7. Repeat on interval

DATA SOURCES (Priority Order):
1. CoinPaprika - FREE, no API key required! (1000 req/day)
2. CoinGecko - FREE with limits (30 req/min)
3. CoinMarketCap - OPTIONAL (requires API key)
"""

import sys
import time
import signal
import logging
import asyncio
import argparse
from datetime import datetime
from typing import Dict, Optional

from config.settings import settings
from api.coinpaprika import CoinPaprikaClient
from api.coingecko import CoinGeckoClient
from api.coinmarketcap import CoinMarketCapClient
from api.aggregator import DataAggregator
from models.coin import Coin
from models.narrative import classifier
from database.db import db
from analytics.engine import analytics
from alerts.detector import detector
from alerts.telegram import TelegramBot

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("crypto_intel.log"),
    ]
)
logger = logging.getLogger(__name__)


class CryptoIntelAgent:
    """Main agent class that orchestrates the crypto intelligence system."""
    
    def __init__(self, test_mode: bool = False):
        self.test_mode = test_mode
        self.running = False
        self.data_aggregator: Optional[DataAggregator] = None
        self.telegram_bot: Optional[TelegramBot] = None
        self.previous_volumes: Dict[str, float] = {}
        self.loop_count = 0
        self.last_source: Optional[str] = None
        
        # Setup signal handlers
        signal.signal(signal.SIGINT, self._handle_shutdown)
        signal.signal(signal.SIGTERM, self._handle_shutdown)
    
    def _handle_shutdown(self, signum, frame):
        """Handle graceful shutdown."""
        logger.info("Shutdown signal received...")
        self.running = False
    
    def initialize(self) -> bool:
        """Initialize all components."""
        logger.info("=" * 50)
        logger.info("Crypto Market Intelligence Agent")
        logger.info("=" * 50)
        logger.info("Initializing...")
        
        # Initialize API clients (all are optional!)
        coinpaprika = CoinPaprikaClient()  # FREE - no key needed
        coingecko = CoinGeckoClient()       # FREE - no key needed
        
        # CoinMarketCap is OPTIONAL - only if key is provided
        cmc = None
        if settings.api.cmc_api_key and settings.api.cmc_api_key != "your_coinmarketcap_api_key_here":
            cmc = CoinMarketCapClient()
            logger.info("✓ CoinMarketCap API key configured (optional)")
        else:
            logger.info("ℹ CoinMarketCap API key not set (optional, not required)")
        
        # Create data aggregator with all sources
        self.data_aggregator = DataAggregator(
            cmc_client=cmc,
            coingecko_client=coingecko,
            coinpaprika_client=coinpaprika
        )
        
        # Test API connections
        logger.info("\nChecking data sources...")
        health = self.data_aggregator.get_health_status()
        
        sources_available = 0
        for source, status in health.items():
            symbol = "✓" if status else "✗"
            logger.info(f"  {symbol} {source.title()}: {'connected' if status else 'unavailable'}")
            if status:
                sources_available += 1
        
        if sources_available == 0:
            logger.error("\n✗ No data sources available!")
            return False
        
        best_source = self.data_aggregator.get_best_source()
        logger.info(f"\n→ Primary source: {best_source.upper()}")
        
        # Initialize Telegram bot (only if configured)
        if settings.telegram.bot_token and settings.telegram.bot_token != "your_telegram_bot_token_here":
            self.telegram_bot = TelegramBot()
            logger.info("✓ Telegram bot configured")
        else:
            logger.warning("ℹ Telegram not configured - alerts will only be logged")
            logger.warning("  Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID to enable")
        
        logger.info("\n" + "=" * 50)
        logger.info("Initialization complete!")
        logger.info("=" * 50 + "\n")
        return True
    
    async def fetch_market_data(self) -> list[Coin]:
        """Fetch market data from the best available free API."""
        logger.info("Fetching market data...")
        
        limit = settings.tracking.top_coins_limit
        
        if self.test_mode:
            limit = 100  # Limit in test mode
        
        # Use the data aggregator to fetch from best source
        coins = self.data_aggregator.fetch_and_combine(limit=limit)
        self.last_source = self.data_aggregator.source_used
        
        if coins:
            logger.info(f"✓ Got {len(coins)} coins from {self.last_source}")
        else:
            logger.error("✗ Failed to fetch market data from any source")
        
        return coins
    
    def update_narrative_mappings(self, coins: list[Coin]):
        """Update narrative classifications for all coins."""
        logger.info("Updating narrative mappings...")
        
        narrative_counts = {}
        for coin in coins:
            for narrative in coin.narratives:
                narrative_counts[narrative] = narrative_counts.get(narrative, 0) + 1
        
        # Save narratives to database
        for narrative, count in narrative_counts.items():
            coins_in_narrative = [c for c in coins if narrative in c.narratives]
            if coins_in_narrative:
                avg_change = sum(c.percent_change_24h for c in coins_in_narrative) / len(coins_in_narrative)
                db.save_narrative(narrative, [], count, avg_change)
        
        logger.info(f"Active narratives: {len(narrative_counts)}")
        
        # Log top narratives
        sorted_narratives = sorted(narrative_counts.items(), key=lambda x: x[1], reverse=True)
        for name, count in sorted_narratives[:10]:
            logger.info(f"  - {name}: {count} coins")
    
    def recalculate_rankings(self, coins: list[Coin]) -> Dict:
        """Recalculate all rankings per narrative."""
        logger.info("Recalculating rankings...")
        
        all_rankings = {}
        
        for timeframe in ["1h", "24h", "7d"]:
            rankings = analytics.compute_narrative_rankings(coins, timeframe)
            all_rankings[timeframe] = rankings
            logger.info(f"  - {timeframe}: {len(rankings)} narratives ranked")
        
        return all_rankings
    
    async def detect_and_send_alerts(
        self, 
        coins: list[Coin], 
        rankings: Dict
    ):
        """Detect alert conditions and send notifications."""
        logger.info("Detecting alerts...")
        
        # Get previous rankings for comparison
        previous_rankings = analytics.get_previous_rankings("24h")
        
        # Detect alerts
        alerts = detector.detect_all_alerts(
            coins=coins,
            rankings=rankings.get("24h", {}),
            previous_rankings=previous_rankings,
            previous_volumes=self.previous_volumes,
        )
        
        if alerts:
            logger.info(f"Detected {len(alerts)} alerts")
            
            # Save alerts to database
            detector.save_alerts(alerts)
            
            # Send via Telegram if configured
            if self.telegram_bot:
                await self.telegram_bot.send_alerts(alerts)
            
            for alert in alerts:
                logger.info(f"  ⚡ {alert.message}")
        else:
            logger.info("No new alerts")
        
        # Store current rankings for next comparison
        for timeframe, ranking in rankings.items():
            analytics.store_rankings(ranking, timeframe)
        
        # Update previous volumes for next comparison
        self.previous_volumes = {c.id: c.volume_24h for c in coins}
    
    def save_snapshots(self, coins: list[Coin]):
        """Save data snapshots for historical analysis."""
        logger.info("Saving snapshots...")
        
        # Update coins in database
        db.upsert_coins(coins)
        
        # Save price history (sample every 5 loops to reduce storage)
        if self.loop_count % 5 == 0:
            db.save_price_snapshots(coins)
            logger.info(f"Saved price snapshots for {len(coins)} coins")
        
        # Cleanup old history periodically
        if self.loop_count % 100 == 0:
            db.cleanup_old_history(days=30)
    
    async def run_once(self):
        """Run a single iteration of the main loop."""
        # Ensure we're initialized
        if self.data_aggregator is None:
            if not self.initialize():
                logger.error("Initialization failed")
                return
        
        try:
            # 1. Fetch market data from FREE APIs
            coins = await self.fetch_market_data()
            if not coins:
                logger.warning("No coins fetched, skipping this cycle")
                return
            
            # 2. Update narrative mappings
            self.update_narrative_mappings(coins)
            
            # 3. Recalculate rankings
            rankings = self.recalculate_rankings(coins)
            
            # 4 & 5. Detect and send alerts
            await self.detect_and_send_alerts(coins, rankings)
            
            # 6. Save snapshots
            self.save_snapshots(coins)
            
            self.loop_count += 1
            logger.info(f"✓ Cycle {self.loop_count} complete (source: {self.last_source})")
            
        except Exception as e:
            logger.error(f"Error in main loop: {e}", exc_info=True)
    
    async def run(self):
        """Main execution loop."""
        if not self.initialize():
            logger.error("Initialization failed, exiting")
            return
        
        self.running = True
        interval = settings.tracking.update_interval_minutes * 60
        
        if self.test_mode:
            interval = 30  # 30 seconds in test mode
        
        logger.info(f"Starting main loop (interval: {interval}s)")
        
        # Send startup message if Telegram configured
        if self.telegram_bot:
            try:
                await self.telegram_bot.send_test_message()
            except Exception as e:
                logger.warning(f"Could not send Telegram startup message: {e}")
        
        while self.running:
            try:
                start_time = time.time()
                
                await self.run_once()
                
                # Calculate sleep time
                elapsed = time.time() - start_time
                sleep_time = max(0, interval - elapsed)
                
                if self.running and sleep_time > 0:
                    logger.info(f"Sleeping for {sleep_time:.0f}s...")
                    await asyncio.sleep(sleep_time)
                    
            except Exception as e:
                logger.error(f"Error in main loop: {e}", exc_info=True)
                await asyncio.sleep(60)  # Wait before retry
        
        logger.info("Agent stopped")
    
    async def run_with_bot(self):
        """Run agent with Telegram bot polling."""
        if not self.initialize():
            logger.error("Initialization failed, exiting")
            return
        
        self.running = True
        
        # Start Telegram bot polling
        if self.telegram_bot:
            await self.telegram_bot.run_polling()
        
        # Run main loop concurrently
        await self.run()


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Crypto Market Intelligence Agent")
    parser.add_argument("--test", action="store_true", help="Run in test mode (100 coins, 30s interval)")
    parser.add_argument("--bot", action="store_true", help="Run with Telegram bot commands")
    parser.add_argument("--once", action="store_true", help="Run once and exit")
    args = parser.parse_args()
    
    print("""
    ╔══════════════════════════════════════════════════════════╗
    ║         🚀 CRYPTO MARKET INTELLIGENCE AGENT 🚀           ║
    ╠══════════════════════════════════════════════════════════╣
    ║  FREE Data Sources:                                      ║
    ║    • CoinPaprika (no API key needed!)                    ║
    ║    • CoinGecko (no API key needed!)                      ║
    ║    • CoinMarketCap (optional, if key provided)           ║
    ╚══════════════════════════════════════════════════════════╝
    """)
    
    agent = CryptoIntelAgent(test_mode=args.test)
    
    if args.once:
        asyncio.run(agent.run_once())
    elif args.bot:
        asyncio.run(agent.run_with_bot())
    else:
        asyncio.run(agent.run())


if __name__ == "__main__":
    main()
