from typing import Optional

import pandas as pd
from fastapi import APIRouter, HTTPException, Query

from ..analytics import indicators, scanner
from ..analytics.levels import day_levels, nearby_levels
from ..ai import analyst
from ..data import provider
from ..data.universe import NIFTY_100

router = APIRouter(prefix="/api")


@router.get("/health")
def health():
    return {"ok": True}


@router.get("/indices")
def indices():
    return provider.get_indices()


@router.get("/suggestions")
def suggestions(capital: float = Query(100000, ge=1000),
                risk_pct: float = Query(0.5, ge=0.1, le=5),
                force: bool = False):
    return scanner.run_scan(capital=capital, risk_pct=risk_pct, force=force)


@router.get("/analysis")
def analysis(capital: float = Query(100000), risk_pct: float = Query(0.5),
             force: bool = False):
    scan = scanner.run_scan(capital=capital, risk_pct=risk_pct, force=force)
    idx = provider.get_indices()
    ai = analyst.daily_analysis(idx, scan["breadth"], scan["suggestions"], force=force)
    return {"ai": ai, "indices": idx, "breadth": scan["breadth"],
            "suggestions": scan["suggestions"], "asof": scan["asof"]}


@router.get("/stocks/{symbol}")
def stock_detail(symbol: str):
    symbol = symbol.upper()
    if symbol not in NIFTY_100:
        raise HTTPException(404, f"{symbol} not in universe")
    d = scanner.get_frame(symbol)
    if d is None:
        raise HTTPException(502, f"no data for {symbol}")
    last = d.iloc[-1]
    close = float(last["Close"])
    return {
        "symbol": symbol,
        "name": NIFTY_100[symbol],
        "price": round(close, 2),
        "metrics": {
            "rsi": round(float(last["rsi"]), 1),
            "adx": round(float(last["adx"]), 1) if pd.notna(last["adx"]) else None,
            "atr": round(float(last["atr"]), 2),
            "ema20": round(float(last["ema20"]), 2),
            "ema50": round(float(last["ema50"]), 2),
            "ema200": round(float(last["ema200"]), 2),
            "rel_vol": round(float(last["rel_vol"]), 2) if pd.notna(last["rel_vol"]) else None,
            "supertrend_dir": int(last["st_dir"]) if pd.notna(last["st_dir"]) else None,
            "macd_hist": round(float(last["macd_hist"]), 3),
            "52w_high": round(float(last["high52w"]), 2) if pd.notna(last["high52w"]) else None,
            "52w_low": round(float(last["low52w"]), 2) if pd.notna(last["low52w"]) else None,
        },
        "levels": day_levels(d),
        "sr": nearby_levels(d, close, float(last["atr"])),
    }


@router.get("/stocks/{symbol}/chart")
def stock_chart(symbol: str, period: str = Query("3mo"), interval: str = Query("1d")):
    symbol = symbol.upper()
    df = provider.get_chart(symbol, period, interval)
    if df is None or df.empty:
        raise HTTPException(502, f"no chart data for {symbol}")
    df = df.copy()
    df["ema20"] = indicators.ema(df["Close"], 20)
    df["ema50"] = indicators.ema(df["Close"], 50)
    df["rsi"] = indicators.rsi(df["Close"])
    if interval not in ("1d", "1wk", "1mo"):
        df["vwap"] = indicators.vwap(df)
    else:
        df["vwap"] = None

    def ts(idx):
        return int(pd.Timestamp(idx).timestamp())

    candles, vol, e20, e50, vw, rs = [], [], [], [], [], []
    for i, r in df.iterrows():
        t = ts(i)
        candles.append({"time": t, "open": round(float(r["Open"]), 2),
                        "high": round(float(r["High"]), 2), "low": round(float(r["Low"]), 2),
                        "close": round(float(r["Close"]), 2)})
        vol.append({"time": t, "value": float(r["Volume"]),
                    "color": "#26a69a88" if r["Close"] >= r["Open"] else "#ef535088"})
        if pd.notna(r["ema20"]):
            e20.append({"time": t, "value": round(float(r["ema20"]), 2)})
        if pd.notna(r["ema50"]):
            e50.append({"time": t, "value": round(float(r["ema50"]), 2)})
        if r.get("vwap") is not None and pd.notna(r["vwap"]):
            vw.append({"time": t, "value": round(float(r["vwap"]), 2)})
        if pd.notna(r["rsi"]):
            rs.append({"time": t, "value": round(float(r["rsi"]), 2)})
    return {"candles": candles, "volume": vol, "ema20": e20,
            "ema50": e50, "vwap": vw, "rsi": rs}


@router.get("/universe")
def universe():
    return {"count": len(NIFTY_100), "symbols": NIFTY_100}


@router.post("/cache/clear")
def clear_cache():
    provider.clear_cache()
    return {"cleared": True}
