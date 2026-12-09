# Solana Meme Coin Hunter — starter

This is a basic, rule-based scanner for Solana token profiles from DexScreener. It sends Telegram alerts for candidates; it does **not** buy or sell tokens and does not guarantee safety or profit.

## GitHub setup
1. Upload `scanner.py`, `README.md`, `state/seen.json`, and `.github/workflows/scan.yml` to your repository, preserving the folder paths.
2. In GitHub repository: Settings → Secrets and variables → Actions → New repository secret.
3. Add `TELEGRAM_BOT_TOKEN` with the BotFather token.
4. Add `TELEGRAM_CHAT_ID` with your Telegram chat ID.
5. Open Actions, enable workflows if asked, select “Scan Solana meme coins”, then choose Run workflow to test.

## Important limitations
- The workflow requests a scan every 5 minutes, but GitHub Actions scheduled runs can be delayed and are not guaranteed real-time or continuous.
- This is a basic heuristic filter, not an AI model or a security audit.
- It does not check RugCheck automatically and does not execute trades.
- Keep the Telegram bot token private. Never commit secrets into files.
- Start with paper trading and independently inspect every token. Meme coins can lose all value rapidly.
