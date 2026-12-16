"""Market data provider — yfinance with TTL caching."""

import time
import threading
from typing import Dict, Optional

import pandas as pd
import yfinance as yf

from ..config import CACHE_TTL_SECONDS
from .universe import INDEX_SYMBOLS, GLOBAL_CUES, NIFTY_100

_cache: Dict[str, tuple] = {}
_lock = threading.Lock()


def _cached(key: str, ttl: int, fn):
    with _lock:
        hit = _cache.get(key)
        if hit and (time.time() - hit[0]) < ttl:
            return hit[1]
    val = fn()
    with _lock:
        _cache[key] = (time.time(), val)
    return val


def _norm_symbol(symbol: str) -> str:
    return symbol if symbol.endswith(".NS") else f"{symbol}.NS"


def get_daily(symbol: str, period: str = "9mo") -> Optional[pd.DataFrame]:
    """Daily OHLCV for one symbol."""
    def _f():
        try:
            df = yf.Ticker(_norm_symbol(symbol)).history(
                period=period, interval="1d", auto_adjust=True
            )
            return df.dropna() if df is not None and not df.empty else None
        except Exception:
            return None
    return _cached(f"daily:{symbol}:{period}", CACHE_TTL_SECONDS * 12, _f)


def get_intraday(symbol: str, interval: str = "15m", period: str = "5d") -> Optional[pd.DataFrame]:
    def _f():
        try:
            df = yf.Ticker(_norm_symbol(symbol)).history(
                period=period, interval=interval, auto_adjust=True
            )
            return df.dropna() if df is not None and not df.empty else None
        except Exception:
            return None
    return _cached(f"intra:{symbol}:{interval}:{period}", CACHE_TTL_SECONDS, _f)


def get_universe_daily(period: str = "9mo") -> Dict[str, pd.DataFrame]:
    """One batched download for the whole universe — far faster than per-symbol."""
    def _f():
        tickers = [_norm_symbol(s) for s in NIFTY_100]
        try:
            raw = yf.download(
                tickers=" ".join(tickers), period=period, interval="1d",
                group_by="ticker", auto_adjust=True, threads=True, progress=False,
            )
        except Exception:
            return {}
        out: Dict[str, pd.DataFrame] = {}
        for sym in NIFTY_100:
            t = _norm_symbol(sym)
            try:
                df = raw[t].dropna() if isinstance(raw.columns, pd.MultiIndex) else raw.dropna()
                if df is not None and len(df) >= 60:
                    out[sym] = df
            except Exception:
                continue
        return out
    return _cached(f"universe:{period}", CACHE_TTL_SECONDS * 12, _f)


def _snapshot_one(symbol: str) -> Optional[dict]:
    try:
        df = yf.Ticker(symbol).history(period="5d", interval="1d")
        if df is None or len(df) < 2:
            return None
        last, prev = df.iloc[-1], df.iloc[-2]
        vals = [float(last["Close"]), float(prev["Close"]),
                float(last["High"]), float(last["Low"])]
        if any(pd.isna(v) for v in vals) or vals[1] == 0:
            return None
        chg = vals[0] - vals[1]
        pct = chg / vals[1] * 100
        return {
            "price": round(float(last["Close"]), 2),
            "change": round(chg, 2),
            "change_pct": round(pct, 2),
            "day_high": round(float(last["High"]), 2),
            "day_low": round(float(last["Low"]), 2),
            "prev_close": round(float(prev["Close"]), 2),
        }
    except Exception:
        return None


def get_indices() -> dict:
    def _f():
        out = {"indian": {}, "global": {}}
        for name, sym in INDEX_SYMBOLS.items():
            s = _snapshot_one(sym)
            if s:
                out["indian"][name] = s
        for name, sym in GLOBAL_CUES.items():
            s = _snapshot_one(sym)
            if s:
                out["global"][name] = s
        return out
    return _cached("indices", CACHE_TTL_SECONDS, _f)


def get_chart(symbol: str, period: str, interval: str) -> Optional[pd.DataFrame]:
    def _f():
        try:
            df = yf.Ticker(_norm_symbol(symbol)).history(
                period=period, interval=interval, auto_adjust=True
            )
            return df.dropna() if df is not None and not df.empty else None
        except Exception:
            return None
    return _cached(f"chart:{symbol}:{period}:{interval}", CACHE_TTL_SECONDS, _f)


def clear_cache():
    with _lock:
        _cache.clear()
