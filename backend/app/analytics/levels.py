"""Support/resistance, pivots, and key day-trading levels."""

from typing import Dict, List

import numpy as np
import pandas as pd


def classic_pivots(high: float, low: float, close: float) -> Dict[str, float]:
    p = (high + low + close) / 3
    r1, s1 = 2 * p - low, 2 * p - high
    r2, s2 = p + (high - low), p - (high - low)
    r3, s3 = high + 2 * (p - low), low - 2 * (high - p)
    return {
        "P": round(p, 2), "R1": round(r1, 2), "R2": round(r2, 2),
        "R3": round(r3, 2), "S1": round(s1, 2), "S2": round(s2, 2),
        "S3": round(s3, 2),
    }


def swing_points(df: pd.DataFrame, window: int = 5) -> Dict[str, List[float]]:
    """Local maxima/minima over the daily frame."""
    highs, lows = [], []
    h, l = df["High"].values, df["Low"].values
    for i in range(window, len(df) - window):
        if h[i] == max(h[i - window:i + window + 1]):
            highs.append(float(h[i]))
        if l[i] == min(l[i - window:i + window + 1]):
            lows.append(float(l[i]))
    return {"highs": highs, "lows": lows}


def nearby_levels(df: pd.DataFrame, price: float, atr_val: float) -> Dict[str, List[float]]:
    """Cluster swing points near current price into usable S/R zones."""
    sp = swing_points(df.tail(120))
    tol = max(atr_val * 0.75, price * 0.005)

    def cluster(points):
        points = sorted(points)
        clusters = []
        for p in points:
            if clusters and abs(p - clusters[-1][-1]) <= tol:
                clusters[-1].append(p)
            else:
                clusters.append([p])
        return [round(float(np.mean(c)), 2) for c in clusters]

    res = [c for c in cluster(sp["highs"]) if c > price]
    sup = [c for c in cluster(sp["lows"]) if c < price]
    return {"resistance": res[:4], "support": sup[-4:][::-1] if sup else []}


def day_levels(df: pd.DataFrame) -> Dict[str, float]:
    """Previous day high/low/close — the most-watched intraday levels."""
    prev = df.iloc[-2] if len(df) >= 2 else df.iloc[-1]
    last = df.iloc[-1]
    out = {
        "pdh": round(float(prev["High"]), 2),
        "pdl": round(float(prev["Low"]), 2),
        "pdc": round(float(prev["Close"]), 2),
        "open": round(float(last["Open"]), 2),
    }
    out.update(classic_pivots(float(prev["High"]), float(prev["Low"]), float(prev["Close"])))
    return out
