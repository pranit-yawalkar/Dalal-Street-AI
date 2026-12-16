"""Technical indicators implemented with pandas/numpy (Wilder-accurate)."""

import numpy as np
import pandas as pd


def ema(s: pd.Series, n: int) -> pd.Series:
    return s.ewm(span=n, adjust=False).mean()


def sma(s: pd.Series, n: int) -> pd.Series:
    return s.rolling(n).mean()


def rsi(close: pd.Series, n: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1 / n, min_periods=n, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / n, min_periods=n, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    out = 100 - 100 / (1 + rs)
    return out.fillna(50)


def macd(close: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9):
    line = ema(close, fast) - ema(close, slow)
    sig = line.ewm(span=signal, adjust=False).mean()
    return line, sig, line - sig


def true_range(df: pd.DataFrame) -> pd.Series:
    pc = df["Close"].shift(1)
    return pd.concat(
        [df["High"] - df["Low"], (df["High"] - pc).abs(), (df["Low"] - pc).abs()],
        axis=1,
    ).max(axis=1)


def atr(df: pd.DataFrame, n: int = 14) -> pd.Series:
    return true_range(df).ewm(alpha=1 / n, min_periods=n, adjust=False).mean()


def bollinger(close: pd.Series, n: int = 20, k: float = 2.0):
    mid = sma(close, n)
    sd = close.rolling(n).std()
    return mid + k * sd, mid, mid - k * sd


def vwap(df: pd.DataFrame) -> pd.Series:
    """Session-anchored VWAP for intraday frames (resets each day)."""
    tp = (df["High"] + df["Low"] + df["Close"]) / 3
    pv = tp * df["Volume"]
    dates = df.index.date
    cum_pv = pv.groupby(dates).cumsum()
    cum_v = df["Volume"].groupby(dates).cumsum()
    return cum_pv / cum_v.replace(0, np.nan)


def adx(df: pd.DataFrame, n: int = 14) -> pd.Series:
    up = df["High"].diff()
    dn = -df["Low"].diff()
    plus_dm = np.where((up > dn) & (up > 0), up, 0.0)
    minus_dm = np.where((dn > up) & (dn > 0), dn, 0.0)
    tr = true_range(df)
    a = tr.ewm(alpha=1 / n, min_periods=n, adjust=False).mean()
    plus_di = 100 * pd.Series(plus_dm, index=df.index).ewm(
        alpha=1 / n, min_periods=n, adjust=False).mean() / a
    minus_di = 100 * pd.Series(minus_dm, index=df.index).ewm(
        alpha=1 / n, min_periods=n, adjust=False).mean() / a
    dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, np.nan)
    return dx.ewm(alpha=1 / n, min_periods=n, adjust=False).mean()


def supertrend(df: pd.DataFrame, n: int = 10, mult: float = 3.0):
    """Returns (supertrend_line, direction) — direction +1 long, -1 short."""
    a = atr(df, n)
    hl2 = (df["High"] + df["Low"]) / 2
    ub = hl2 + mult * a
    lb = hl2 - mult * a

    st = pd.Series(np.nan, index=df.index)
    direction = pd.Series(1, index=df.index)
    fub, flb = ub.copy(), lb.copy()

    for i in range(1, len(df)):
        fub.iloc[i] = ub.iloc[i] if (ub.iloc[i] < fub.iloc[i - 1] or df["Close"].iloc[i - 1] > fub.iloc[i - 1]) else fub.iloc[i - 1]
        flb.iloc[i] = lb.iloc[i] if (lb.iloc[i] > flb.iloc[i - 1] or df["Close"].iloc[i - 1] < flb.iloc[i - 1]) else flb.iloc[i - 1]
        if st.iloc[i - 1] == fub.iloc[i - 1]:
            direction.iloc[i] = -1 if df["Close"].iloc[i] <= fub.iloc[i] else 1
        else:
            direction.iloc[i] = 1 if df["Close"].iloc[i] >= flb.iloc[i] else -1
        st.iloc[i] = flb.iloc[i] if direction.iloc[i] == 1 else fub.iloc[i]
    return st, direction


def enrich(df: pd.DataFrame) -> pd.DataFrame:
    """Add the standard indicator columns to a daily OHLCV frame."""
    d = df.copy()
    d["ema20"] = ema(d["Close"], 20)
    d["ema50"] = ema(d["Close"], 50)
    d["ema200"] = ema(d["Close"], 200)
    d["rsi"] = rsi(d["Close"])
    m, s, h = macd(d["Close"])
    d["macd"], d["macd_signal"], d["macd_hist"] = m, s, h
    d["atr"] = atr(d)
    d["bb_u"], d["bb_m"], d["bb_l"] = bollinger(d["Close"])
    d["adx"] = adx(d)
    d["supertrend"], d["st_dir"] = supertrend(d)
    d["vol_sma20"] = sma(d["Volume"], 20)
    d["rel_vol"] = d["Volume"] / d["vol_sma20"].replace(0, np.nan)
    d["high20"] = d["High"].rolling(20).max()
    d["low20"] = d["Low"].rolling(20).min()
    d["high52w"] = d["High"].rolling(252, min_periods=60).max()
    d["low52w"] = d["Low"].rolling(252, min_periods=60).min()
    return d
