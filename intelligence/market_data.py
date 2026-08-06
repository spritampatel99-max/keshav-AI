"""
KESHAV Market Data — real-time stocks, crypto, currency (all free, no API key)
Stocks:   Stooq (free CSV endpoint)
Crypto:   CoinGecko (free public API)
Currency: exchangerate.host (free, no key)
"""
import urllib.request, urllib.parse, json, logging
logger = logging.getLogger("Keshav.Market")

TIMEOUT = 5
UA = "Mozilla/5.0"

def _get(url: str) -> str | None:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return r.read().decode("utf-8", errors="ignore")
    except Exception as ex:
        logger.warning(f"market fetch {url}: {ex}")
        return None


def get_stock_price(symbol: str) -> str | None:
    """
    Get real-time-ish stock price via Stooq (free, no key, ~15min delayed).
    symbol example: AAPL, TSLA, RELIANCE.IN (Indian stocks use .IN suffix on some feeds)
    """
    symbol = symbol.strip().upper()
    data = _get(f"https://stooq.com/q/l/?s={symbol.lower()}&f=sd2t2ohlcv&h&e=csv")
    if not data:
        return None
    lines = data.strip().split("\n")
    if len(lines) < 2:
        return None
    try:
        parts = lines[1].split(",")
        # Symbol,Date,Time,Open,High,Low,Close,Volume
        close = parts[6]
        if close in ("N/D", ""):
            return None
        return f"{symbol} is currently trading at {close}."
    except Exception:
        return None


def get_crypto_price(coin: str) -> str | None:
    """Get real-time crypto price via CoinGecko (free, no key)."""
    coin_map = {
        "bitcoin":"bitcoin","btc":"bitcoin",
        "ethereum":"ethereum","eth":"ethereum",
        "dogecoin":"dogecoin","doge":"dogecoin",
        "solana":"solana","sol":"solana",
        "cardano":"cardano","ada":"cardano",
        "ripple":"ripple","xrp":"ripple",
        "litecoin":"litecoin","ltc":"litecoin",
        "bnb":"binancecoin","binance":"binancecoin",
    }
    coin_id = coin_map.get(coin.lower().strip(), coin.lower().strip())
    data = _get(f"https://api.coingecko.com/api/v3/simple/price?ids={coin_id}&vs_currencies=usd,inr")
    if not data:
        return None
    try:
        obj = json.loads(data)
        prices = obj.get(coin_id)
        if not prices:
            return None
        usd = prices.get("usd")
        inr = prices.get("inr")
        parts = []
        if usd: parts.append(f"${usd:,.2f}")
        if inr: parts.append(f"₹{inr:,.2f}")
        return f"{coin.title()} is currently worth {' / '.join(parts)}."
    except Exception:
        return None


def get_exchange_rate(from_currency: str, to_currency: str, amount: float = 1.0) -> str | None:
    """Get real-time currency exchange rate (free, no key)."""
    frm = from_currency.strip().upper()
    to  = to_currency.strip().upper()
    data = _get(f"https://api.exchangerate-api.com/v4/latest/{frm}")
    if not data:
        return None
    try:
        obj = json.loads(data)
        rate = obj.get("rates", {}).get(to)
        if not rate:
            return None
        result = amount * rate
        return f"{amount} {frm} equals {result:.2f} {to}."
    except Exception:
        return None


def parse_and_answer(text: str) -> str | None:
    """
    Route a natural-language market query to the right function.
    e.g. "bitcoin price", "AAPL stock", "convert 100 USD to INR"
    """
    q = text.lower()

    if "stock" in q or "share price" in q:
        # Extract likely ticker (uppercase word or known company keyword)
        import re
        m = re.search(r"\b([A-Z]{2,5})\b", text)
        symbol = m.group(1) if m else None
        if symbol:
            return get_stock_price(symbol)

    crypto_keywords = ["bitcoin","btc","ethereum","eth","dogecoin","doge",
                        "solana","sol","cardano","ripple","xrp","crypto"]
    for kw in crypto_keywords:
        if kw in q:
            return get_crypto_price(kw)

    if "exchange rate" in q or ("convert" in q and any(c in q for c in ["usd","inr","eur","gbp"])):
        import re
        m = re.search(r"([\d.]+)?\s*(\w{3})\s+to\s+(\w{3})", q)
        if m:
            amount = float(m.group(1)) if m.group(1) else 1.0
            return get_exchange_rate(m.group(2), m.group(3), amount)

    return None
