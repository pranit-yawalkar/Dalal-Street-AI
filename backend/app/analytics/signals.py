"""Turn a detected setup into a concrete trade plan:
entry trigger, stop loss (structure + ATR), targets, R:R, position size.
"""

import math
from typing import Optional

import pandas as pd

from .levels import nearby_levels


def build_trade(setup: dict, d: pd.DataFrame, capital: float, risk_pct: float) -> Optional[dict]:
    last = d.iloc[-1]
    close = float(last["Close"])
    atr_val = float(last["atr"])
    side = setup["side"]
    lv = nearby_levels(d, close, atr_val)

    if side == "LONG":
        entry = round(max(setup["trigger"], close) * 1.001, 2)
        # SL candidates: structure (nearest support / recent low) and ATR
        structural = [s for s in lv["support"] if s < entry]
        struct_sl = (max(structural) - 0.05 * atr_val) if structural else entry - 2 * atr_val
        atr_sl = entry - 1.5 * atr_val
        sl = round(min(struct_sl, atr_sl) if struct_sl < entry - 0.5 * atr_val else atr_sl, 2)
        risk = entry - sl
        if risk <= 0:
            return None
        t1 = round(entry + 1.5 * risk, 2)
        t2 = round(entry + 2.5 * risk, 2)
        resist_above = [r for r in lv["resistance"] if r > entry]
        supply_zone = resist_above[0] if resist_above else None
    else:  # SHORT (intraday only)
        entry = round(min(setup["trigger"], close) * 0.999, 2)
        structural = [r for r in lv["resistance"] if r > entry]
        struct_sl = (min(structural) + 0.05 * atr_val) if structural else entry + 2 * atr_val
        atr_sl = entry + 1.5 * atr_val
        sl = round(max(struct_sl, atr_sl) if struct_sl > entry + 0.5 * atr_val else atr_sl, 2)
        risk = sl - entry
        if risk <= 0:
            return None
        t1 = round(entry - 1.5 * risk, 2)
        t2 = round(entry - 2.5 * risk, 2)
        sup_below = [s for s in lv["support"] if s < entry]
        supply_zone = sup_below[0] if sup_below else None  # demand zone for shorts

    rr = round(abs(t1 - entry) / risk, 2)
    if rr < 1.2:
        return None

    risk_amt = capital * risk_pct / 100
    qty_by_risk = math.floor(risk_amt / risk) if risk > 0 else 0
    qty_affordable = math.floor(capital / entry)
    qty = min(qty_by_risk, qty_affordable)

    return {
        "side": side,
        "entry": entry,
        "stop_loss": sl,
        "target_1": t1,
        "target_2": t2,
        "risk_per_share": round(risk, 2),
        "risk_reward": rr,
        "qty": qty,
        "position_value": round(qty * entry, 2),
        "max_loss": round(qty * risk, 2),
        "atr": round(atr_val, 2),
        "atr_pct": round(atr_val / close * 100, 2),
        "supply_zone": supply_zone,
        "supports": lv["support"][:3],
        "resistances": lv["resistance"][:3],
        "exit_time": "15:15 IST (square off intraday)",
    }
