import json
import os
import urllib.request
from datetime import datetime, timezone

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")
SEEN_FILE = "state/seen.json"

MIN_LIQUIDITY_USD = 20_000
MIN_VOLUME_24H_USD = 30_000
MIN_TXNS_1H = 25
MIN_POOL_AGE_MINUTES = 15
MAX_POOL_AGE_DAYS = 14
MAX_TOKENS_PER_RUN = 12

def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "SolanaMemeCoinHunter/1.0"})
    with urllib.request.urlopen(req, timeout=20) as response:
        return json.loads(response.read().decode("utf-8"))

def load_seen():
    try:
        with open(SEEN_FILE, "r", encoding="utf-8") as f:
            return set(json.load(f))
    except (FileNotFoundError, json.JSONDecodeError):
        return set()

def save_seen(seen):
    os.makedirs("state", exist_ok=True)
    with open(SEEN_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted(seen), f, indent=2)

def send_telegram(message):
    if not BOT_TOKEN or not CHAT_ID:
        print("Telegram secrets are not configured; printing alert instead:")
        print(message)
        return
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = json.dumps({"chat_id": CHAT_ID, "text": message, "disable_web_page_preview": True}).encode()
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as response:
        print(response.read().decode("utf-8"))

def main():
    seen = load_seen()
    profiles = get_json("https://api.dexscreener.com/token-profiles/latest/v1")
    candidates = []
    for item in profiles:
        if item.get("chainId") != "solana":
            continue
        address = item.get("tokenAddress")
        if not address or address in seen:
            continue
        try:
            data = get_json(f"https://api.dexscreener.com/token-pairs/v1/solana/{address}")
        except Exception as exc:
            print(f"Skipping {address}: {exc}")
            continue
        if not isinstance(data, list):
            continue
        pairs = [p for p in data if p.get("chainId") == "solana"]
        if not pairs:
            continue
        pair = max(pairs, key=lambda p: float((p.get("liquidity") or {}).get("usd") or 0))
        liquidity = float((pair.get("liquidity") or {}).get("usd") or 0)
        volume = float((pair.get("volume") or {}).get("h24") or 0)
        txns = (pair.get("txns") or {}).get("h1") or {}
        txns_1h = int(txns.get("buys") or 0) + int(txns.get("sells") or 0)
        created = pair.get("pairCreatedAt")
        if not created:
            continue
        age_minutes = (datetime.now(timezone.utc).timestamp() * 1000 - created) / 60000
        age_days = age_minutes / 1440
        if liquidity < MIN_LIQUIDITY_USD or volume < MIN_VOLUME_24H_USD:
            continue
        if txns_1h < MIN_TXNS_1H or age_minutes < MIN_POOL_AGE_MINUTES or age_days > MAX_POOL_AGE_DAYS:
            continue
        score = 0
        score += 30 if liquidity >= 50_000 else 20
        score += 25 if volume >= 100_000 else 15
        score += 25 if txns_1h >= 100 else 15
        score += 20 if age_minutes >= 60 else 10
        candidates.append((score, address, pair, liquidity, volume, txns_1h, age_minutes))
        seen.add(address)
        if len(candidates) >= MAX_TOKENS_PER_RUN:
            break

    candidates.sort(reverse=True, key=lambda x: x[0])
    for score, address, pair, liquidity, volume, txns_1h, age in candidates:
        base = pair.get("baseToken") or {}
        name = base.get("name") or "Unknown"
        symbol = base.get("symbol") or "?"
        url = pair.get("url") or f"https://dexscreener.com/solana/{address}"
        msg = (
            "PAPER-TRADE CANDIDATE — NOT A BUY SIGNAL\n\n"
            f"{name} ({symbol})\n"
            f"Score: {score}/100 (heuristic)\n"
            f"Liquidity: ${liquidity:,.0f}\n"
            f"24h volume: ${volume:,.0f}\n"
            f"Transactions, last hour: {txns_1h}\n"
            f"Pool age: {age:.0f} minutes\n"
            f"DexScreener: {url}\n\n"
            "Check contract, holders, liquidity locks, mint/freeze authority and rug risks manually. "
            "This scanner does not verify safety and does not place trades."
        )
        send_telegram(msg)

    save_seen(seen)
    print(f"Finished. New candidates: {len(candidates)}")

if __name__ == "__main__":
    main()
