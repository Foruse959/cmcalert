# 🚀 Crypto Market Intelligence Agent

A Python-based autonomous agent that monitors global cryptocurrency markets, classifies coins by narrative, identifies top pumped/dumped coins per narrative, and delivers real-time alerts via Telegram.

## ✨ Works 100% FREE - No API Keys Required!

This agent uses **free APIs** by default:
- **CoinPaprika** - No API key needed, 1000 requests/day
- **CoinGecko** - No API key needed, 30 requests/min
- **CoinMarketCap** - Optional (if you have a key)

## Features

- **Real-time Market Monitoring**: Tracks top 2000 cryptocurrencies
- **Narrative Classification**: Auto-classifies coins into narratives (DeFi, Meme, AI, Layer 1, etc.)
- **Rankings Per Narrative**: Top 10 pumps and dumps for each narrative
- **Smart Alerts**: Price spikes, volume surges, ranking changes, and momentum shifts
- **Telegram Integration**: Formatted alerts and interactive commands
- **Historical Data**: SQLite database for trend analysis

## Quick Start

### 1. Install Dependencies

```bash
cd crypto-intel-agent
pip install -r requirements.txt
```

### 2. Run Immediately (No API Keys Needed!)

```bash
# Test mode - works out of the box!
python main.py --test

# Single run
python main.py --once

# Full mode (continuous monitoring)
python main.py
```

### 3. (Optional) Configure Telegram for Alerts

If you want to receive alerts via Telegram:

```bash
copy .env.example .env
```

Edit `.env`:
```env
TELEGRAM_BOT_TOKEN=your_telegram_bot_token
TELEGRAM_CHAT_ID=your_chat_id
```

Get your bot token from [@BotFather](https://t.me/BotFather) on Telegram.

### 4. (Optional) Add CoinMarketCap Key

For potentially better data, add a CMC key (free tier available):
```env
CMC_API_KEY=your_key_here
```

## Data Sources

| Command | Description |
|---------|-------------|
| `/start` | Welcome message and help |
| `/narratives` | List all active narratives |
| `/pumps [narrative]` | Top 10 gainers (optional: filter by narrative) |
| `/dumps [narrative]` | Top 10 losers (optional: filter by narrative) |
| `/momentum` | Narrative momentum overview |
| `/status` | Market summary |

## Project Structure

```
crypto-intel-agent/
├── config/
│   └── settings.py          # Configuration management
├── api/
│   ├── coinmarketcap.py     # CoinMarketCap API client
│   └── coingecko.py         # CoinGecko fallback client
├── models/
│   ├── coin.py              # Coin data model
│   ├── narrative.py         # Narrative classification
│   └── alert.py             # Alert data model
├── database/
│   └── db.py                # SQLite database layer
├── analytics/
│   └── engine.py            # Price analysis & ranking
├── alerts/
│   ├── detector.py          # Alert condition detection
│   └── telegram.py          # Telegram bot integration
├── tests/
│   ├── test_narrative.py    # Narrative tests
│   ├── test_analytics.py    # Analytics tests
│   └── test_api_integration.py  # API tests
├── main.py                  # Main execution loop
├── requirements.txt         # Dependencies
└── .env.example             # Environment template
```

## Supported Narratives

The agent auto-classifies coins into these narratives:

- **Meme**: DOGE, SHIB, PEPE, etc.
- **DeFi**: AAVE, UNI, LINK, etc.
- **Layer 1**: BTC, ETH, SOL, etc.
- **Layer 2**: MATIC, ARB, OP, etc.
- **AI**: FET, AGIX, RNDR, etc.
- **Gaming**: AXS, SAND, MANA, etc.
- **NFT**: APE, BLUR, etc.
- **And more...**

New narratives are auto-discovered from API tags.

## Alert Types

| Alert Type | Trigger Condition |
|------------|-------------------|
| 🚀 Price Spike | +15% in 24h (configurable) |
| 📉 Price Drop | -10% in 24h (configurable) |
| 🔥 Volume Spike | +300% volume vs 24h avg |
| 📈 Top Pump Entry | Coin enters Top 10 pumps in narrative |
| 📉 Top Dump Entry | Coin enters Top 10 dumps in narrative |
| ⚡ Narrative Shift | Narrative-wide momentum change |

## Configuration Options

```env
# Alert Thresholds
PUMP_THRESHOLD=15.0         # % change for pump alert
DUMP_THRESHOLD=-10.0        # % change for dump alert
VOLUME_SPIKE_THRESHOLD=300.0  # % volume increase

# Tracking
TOP_COINS_LIMIT=2000        # Number of coins to track
UPDATE_INTERVAL_MINUTES=5   # Update frequency
```

## Running Tests

```bash
# All tests
python -m pytest tests/ -v

# Specific test file
python -m pytest tests/test_analytics.py -v
```

## License

MIT License
