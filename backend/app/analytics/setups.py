"""Intraday setup detectors + scoring for liquid large-cap stocks.

Each detector inspects the enriched daily frame and returns a setup dict or
None. A score 0-100 ranks how clean the setup is.
"""

from typing import Dict, List, Optional

import pandas as pd


def _features(d: pd.DataFrame) -> dict:
    last, prev = d.iloc[-1], d.iloc[-2]
    close, pdc = float(last["Close"]), float(prev["Close"])
    atr_val = float(last["atr"])
    prior_high20 = float(d["High"].iloc[-21:-1].max())
    prior_low20 = float(d["Low"].iloc[-21:-1].min())
    return {
        "close": close, "pdc": pdc,
        "change_pct": (close - pdc) / pdc * 100,
        "gap_pct": (float(last["Open"]) - pdc) / pdc * 100,
        "atr": atr_val,
        "atr_pct": atr_val / close * 100,
        "rsi": float(last["rsi"]),
        "adx": float(last["adx"]) if pd.notna(last["adx"]) else 0.0,
        "macd_hist": float(last["macd_hist"]),
        "macd_hist_prev": float(prev["macd_hist"]),
        "ema20": float(last["ema20"]), "ema50": float(last["ema50"]),
        "ema200": float(last["ema200"]),
        "bull_stack": close > float(last["ema20"]) > float(last["ema50"]),
        "bear_stack": close < float(last["ema20"]) < float(last["ema50"]),
        "rel_vol": float(last["rel_vol"]) if pd.notna(last["rel_vol"]) else 1.0,
        "prior_high20": prior_high20,
        "prior_low20": prior_low20,
        "dist_high20_pct": (prior_high20 - close) / close * 100,
        "dist_low20_pct": (close - prior_low20) / close * 100,
        "st_dir": int(last["st_dir"]) if pd.notna(last["st_dir"]) else 0,
        "bb_u": float(last["bb_u"]), "bb_l": float(last["bb_l"]),
        "day_high": float(last["High"]), "day_low": float(last["Low"]),
        "pdh": float(prev["High"]), "pdl": float(prev["Low"]),
    }


def _tradable(f: dict) -> bool:
    # Beginner-friendly volatility band: enough movement, not crazy
    return 0.7 <= f["atr_pct"] <= 5.0 and f["rel_vol"] >= 0.8


def _score(f: dict, weights: dict) -> int:
    s = 0.0
    for k, w in weights.items():
        if f.get(k):
            s += w
    return int(min(100, round(s)))


def detect(symbol: str, d: pd.DataFrame) -> List[dict]:
    f = _features(d)
    out: List[dict] = []
    if not _tradable(f):
        return out

    # 1. Breakout long — price pressing into the 20-day high on volume
    if (f["dist_high20_pct"] <= 1.5 and f["close"] > f["ema20"] > f["ema50"]
            and 50 <= f["rsi"] <= 75 and f["rel_vol"] >= 1.2):
        out.append({
            "setup": "BREAKOUT_LONG",
            "label": "20-Day High Breakout",
            "side": "LONG",
            "trigger": round(f["prior_high20"] * 1.001, 2),
            "score": _score(f, {
                "bull_stack": 25, "st_dir": 15,
            }) + (20 if f["rel_vol"] >= 1.5 else 12)
            + (15 if f["adx"] >= 20 else 8)
            + (15 if 55 <= f["rsi"] <= 70 else 8)
            + (15 if f["dist_high20_pct"] <= 0.8 else 8)
            + (10 if f["atr_pct"] <= 3.5 else 5),
        })

    # 2. Pullback long — uptrend, price resting on EMA20
    dist_ema20 = (f["close"] - f["ema20"]) / f["close"] * 100
    if (f["bull_stack"] and -1.0 <= dist_ema20 <= 2.0
            and 40 <= f["rsi"] <= 62 and f["macd_hist"] > f["macd_hist_prev"]):
        out.append({
            "setup": "PULLBACK_LONG",
            "label": "EMA20 Pullback (trend continuation)",
            "side": "LONG",
            "trigger": round(f["day_high"], 2),
            "score": (25 if f["bull_stack"] else 0)
            + (20 if f["adx"] >= 18 else 10)
            + (15 if 45 <= f["rsi"] <= 58 else 8)
            + (15 if f["st_dir"] == 1 else 5)
            + (15 if f["rel_vol"] <= 1.3 else 8)  # quiet pullback is healthy
            + (10 if f["atr_pct"] <= 3.0 else 5),
        })

    # 3. Gap momentum long — gapped up and holding above prior day high
    if (f["gap_pct"] >= 0.8 and f["day_low"] > f["pdh"] * 0.995
            and f["rel_vol"] >= 1.4 and f["close"] > f["ema20"]):
        out.append({
            "setup": "GAP_MOMENTUM_LONG",
            "label": "Gap & Go Momentum",
            "side": "LONG",
            "trigger": round(f["day_high"], 2),
            "score": 20 + (20 if f["rel_vol"] >= 2 else 12)
            + (20 if f["gap_pct"] >= 1.5 else 12)
            + (15 if f["close"] > f["pdh"] else 8)
            + (15 if f["bull_stack"] else 8)
            + (10 if 50 <= f["rsi"] <= 75 else 5),
        })

    # 4. Breakdown short — mirror of breakout (intraday only, cash segment)
    if (f["dist_low20_pct"] <= 1.5 and f["close"] < f["ema20"] < f["ema50"]
            and 25 <= f["rsi"] <= 50 and f["rel_vol"] >= 1.2):
        out.append({
            "setup": "BREAKDOWN_SHORT",
            "label": "20-Day Low Breakdown",
            "side": "SHORT",
            "intraday_only": True,
            "trigger": round(f["prior_low20"] * 0.999, 2),
            "score": (25 if f["bear_stack"] else 0)
            + (20 if f["rel_vol"] >= 1.5 else 12)
            + (15 if f["adx"] >= 20 else 8)
            + (15 if 30 <= f["rsi"] <= 45 else 8)
            + (15 if f["dist_low20_pct"] <= 0.8 else 8)
            + (10 if f["atr_pct"] <= 3.5 else 5),
        })

    # 5. Oversold bounce — counter-trend, flagged higher risk
    if (f["rsi"] <= 33 and f["close"] > f["bb_l"] * 1.01
            and f["day_low"] <= f["bb_l"] and f["close"] > f["pdl"]):
        out.append({
            "setup": "OVERSOLD_BOUNCE",
            "label": "Oversold Bounce (counter-trend, higher risk)",
            "side": "LONG",
            "trigger": round(f["day_high"], 2),
            "risk_note": "Counter-trend — use half size",
            "score": 15 + (20 if f["rsi"] <= 28 else 12)
            + (20 if f["day_low"] <= f["bb_l"] else 10)
            + (15 if f["close"] > f["ema200"] else 5)
            + (15 if f["rel_vol"] >= 1.2 else 8)
            + 10,
        })

    return out
