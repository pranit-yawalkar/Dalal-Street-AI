"""Scan the universe, detect setups, and build ranked trade suggestions."""

import time
from typing import Optional

import pandas as pd

from ..config import DEFAULT_CAPITAL, DEFAULT_RISK_PCT, SCAN_CACHE_TTL_SECONDS
from ..data import provider
from ..data.universe import NIFTY_100, SECTORS
from . import indicators, setups
from .levels import day_levels
from .signals import build_trade

_scan_cache = {"ts": 0.0, "data": None}


def market_breadth(universe: dict) -> dict:
    up = down = flat = 0
    above_ema20 = 0
    gainers, losers = [], []
    for sym, d in universe.items():
        if d is None or len(d) < 2:
            continue
        chg = (float(d["Close"].iloc[-1]) - float(d["Close"].iloc[-2])) / float(d["Close"].iloc[-2]) * 100
        if chg > 0.25:
            up += 1
        elif chg < -0.25:
            down += 1
        else:
            flat += 1
        e20 = d["Close"].ewm(span=20, adjust=False).mean().iloc[-1]
        if float(d["Close"].iloc[-1]) > float(e20):
            above_ema20 += 1
        row = {"symbol": sym, "name": NIFTY_100.get(sym, sym), "change_pct": round(chg, 2),
               "price": round(float(d["Close"].iloc[-1]), 2)}
        (gainers if chg > 0 else losers).append(row)
    gainers.sort(key=lambda x: -x["change_pct"])
    losers.sort(key=lambda x: x["change_pct"])
    total = max(up + down + flat, 1)
    return {
        "advancers": up, "decliners": down, "unchanged": flat,
        "pct_above_ema20": round(above_ema20 / total * 100, 1),
        "top_gainers": gainers[:6],
        "top_losers": losers[:6],
    }


def run_scan(capital: float = DEFAULT_CAPITAL, risk_pct: float = DEFAULT_RISK_PCT,
             force: bool = False) -> dict:
    if not force and _scan_cache["data"] and (time.time() - _scan_cache["ts"]) < SCAN_CACHE_TTL_SECONDS:
        cached = _scan_cache["data"]
        # re-run position sizing only — cheap
        for s in cached["suggestions"]:
            tr = build_trade(
                {"side": s["side"], "trigger": s["trigger"]},
                cached["_frames"].get(s["symbol"]), capital, risk_pct)
            if tr:
                s["trade"] = tr
        out = {k: v for k, v in cached.items() if k != "_frames"}
        out["capital"], out["risk_pct"] = capital, risk_pct
        return out

    universe = provider.get_universe_daily()
    suggestions = []
    frames = {}
    for sym, raw in universe.items():
        try:
            d = indicators.enrich(raw.tail(160))
            found = setups.detect(sym, d)
            if not found:
                continue
            frames[sym] = d
            best = max(found, key=lambda x: x["score"])
            trade = build_trade(best, d, capital, risk_pct)
            if not trade or trade["qty"] <= 0:
                continue
            last = d.iloc[-1]
            suggestions.append({
                "symbol": sym,
                "name": NIFTY_100.get(sym, sym),
                "sector": SECTORS.get(sym, "Other"),
                "price": round(float(last["Close"]), 2),
                "change_pct": round((float(last["Close"]) - float(d["Close"].iloc[-2])) / float(d["Close"].iloc[-2]) * 100, 2),
                "setup": best["setup"],
                "setup_label": best["label"],
                "side": best["side"],
                "trigger": best["trigger"],
                "intraday_only": best.get("intraday_only", False),
                "risk_note": best.get("risk_note"),
                "score": min(100, best["score"]),
                "metrics": {
                    "rsi": round(float(last["rsi"]), 1),
                    "adx": round(float(last["adx"]), 1) if pd.notna(last["adx"]) else None,
                    "rel_vol": round(float(last["rel_vol"]), 2) if pd.notna(last["rel_vol"]) else None,
                    "atr_pct": round(float(last["atr"]) / float(last["Close"]) * 100, 2),
                },
                "levels": day_levels(d),
                "trade": trade,
            })
        except Exception:
            continue

    suggestions.sort(key=lambda x: -x["score"])
    result = {
        "asof": time.strftime("%Y-%m-%d %H:%M:%S"),
        "capital": capital,
        "risk_pct": risk_pct,
        "breadth": market_breadth(universe),
        "suggestions": suggestions[:15],
        "total_scanned": len(universe),
        "setups_found": len(suggestions),
        "_frames": frames,
    }
    _scan_cache["ts"] = time.time()
    _scan_cache["data"] = result
    return {k: v for k, v in result.items() if k != "_frames"}


def get_frame(symbol: str) -> Optional[pd.DataFrame]:
    cached = _scan_cache.get("data")
    if cached and symbol in cached.get("_frames", {}):
        return cached["_frames"][symbol]
    raw = provider.get_daily(symbol)
    return indicators.enrich(raw.tail(160)) if raw is not None else None
