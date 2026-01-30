# 🚂 Railway Deployment Guide

Deploy your Crypto Market Intelligence Agent on Railway for 24/7 monitoring.

## Quick Deploy (3 Steps)

### 1. Push to GitHub

```bash
cd C:\Users\STUDENT\.gemini\antigravity\scratch\crypto-intel-agent
git init
git add .
git commit -m "Initial commit - Crypto Intel Agent"
git remote add origin https://github.com/YOUR_USERNAME/crypto-intel-agent.git
git push -u origin main
```

### 2. Deploy on Railway

1. Go to [railway.app](https://railway.app) and sign in
2. Click **"New Project"** → **"Deploy from GitHub repo"**
3. Select your `crypto-intel-agent` repository
4. Railway will auto-detect Python and start building

### 3. Set Environment Variables

In Railway Dashboard → Your Project → **Variables**, add:

| Variable | Value | Required |
|----------|-------|----------|
| `CMC_API_KEY` | Your CoinMarketCap API key | ✅ Yes |
| `TELEGRAM_BOT_TOKEN` | From @BotFather | ✅ Yes |
| `TELEGRAM_CHAT_ID` | Your chat ID | ✅ Yes |
| `UPDATE_INTERVAL_MINUTES` | `5` | Optional |
| `TOP_COINS_LIMIT` | `2000` | Optional |

## Getting Your Telegram Chat ID

1. Message [@userinfobot](https://t.me/userinfobot) on Telegram
2. It will reply with your Chat ID
3. Or add the bot to a group and use the group's chat ID

## Monitoring

- **Logs**: Railway Dashboard → Deployments → View Logs
- **Restart**: Dashboard → Settings → Restart
- **Redeploy**: Push to GitHub, Railway auto-deploys

## Cost

Railway Free Tier includes:
- 500 hours/month of runtime
- No credit card required
- Perfect for this bot!

## Troubleshooting

### Bot not sending messages?
- Check `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` are correct
- Make sure you've started a chat with your bot first

### API errors?
- Verify `CMC_API_KEY` is set correctly
- The bot will fall back to free APIs if CMC fails

### Database persistence?
- Add a Railway Volume for persistent storage
- Or the bot recreates the database on restart (alert history lost)

## Files Created for Railway

- `Procfile` - Start command
- `railway.json` - Deploy configuration
- `.python-version` - Python 3.11
- `.gitignore` - Excludes local files – 
