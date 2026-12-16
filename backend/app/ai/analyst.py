"""AI market analyst — narrates computed metrics via OpenAI, with a
rule-based fallback so the app works without an API key.

The LLM only explains numbers we computed; it never invents prices.
"""

import json
import time
from typing import Optional

from ..config import OPENAI_API_KEY, OPENAI_MODEL

_ai_cache = {"ts": 0.0, "data": None}
AI_TTL = 1800  # 30 min


def _fallback_analysis(indices: dict, breadth: dict, suggestions: list) -> dict:
    nifty = indices.get("indian", {}).get("NIFTY 50", {})
    vix = indices.get("indian", {}).get("INDIA VIX", {})
    bias = "BULLISH" if nifty.get("change_pct", 0) > 0.3 else \
           "BEARISH" if nifty.get("change_pct", 0) < -0.3 else "NEUTRAL"
    adv, dec = breadth.get("advancers", 0), breadth.get("decliners", 0)
    breadth_txt = "positive" if adv > dec else "negative" if dec > adv else "mixed"
    longs = [s for s in suggestions if s["side"] == "LONG"]
    top = suggestions[:3]
    top_txt = ", ".join(f"{t['symbol']} ({t['setup_label']}, score {t['score']})" for t in top) or "none"

    regime = "trending" if abs(nifty.get("change_pct", 0)) > 0.5 else "rangebound"
    summary = (
        f"Nifty 50 is {nifty.get('change_pct', 0):+.2f}% at {nifty.get('price', 'NA')}. "
        f"Market breadth is {breadth_txt} ({adv} advancing / {dec} declining), "
        f"with {breadth.get('pct_above_ema20', 0)}% of the universe above its 20-EMA. "
        f"India VIX at {vix.get('price', 'NA')} suggests "
        f"{'elevated' if vix.get('price', 0) > 15 else 'calm'} volatility. "
        f"The session looks {regime} with a {bias.lower()} bias."
    )
    return {
        "bias": bias,
        "regime": regime,
        "summary": summary,
        "key_points": [
            f"Breadth {breadth_txt}: {adv}/{dec} advancing/declining",
            f"{len(longs)} long setups vs {len(suggestions) - len(longs)} short setups detected",
            f"Top scored setups: {top_txt}",
            "Respect stop losses — intraday positions must be squared off by 15:15 IST",
        ],
        "trading_plan": (
            f"Bias for the day: {bias}. Prefer {len(longs)} long setups in strong stocks "
            f"while breadth is {breadth_txt}. Wait for the entry trigger — do not chase. "
            "Risk 0.5% of capital per trade maximum."
        ),
        "source": "rules",
    }


def daily_analysis(indices: dict, breadth: dict, suggestions: list,
                   force: bool = False) -> dict:
    if not force and _ai_cache["data"] and (time.time() - _ai_cache["ts"]) < AI_TTL:
        return _ai_cache["data"]

    result: Optional[dict] = None
    if OPENAI_API_KEY:
        try:
            from openai import OpenAI
            client = OpenAI(api_key=OPENAI_API_KEY, timeout=30)
            payload = {
                "indices": indices,
                "breadth": breadth,
                "top_setups": [
                    {
                        "symbol": s["symbol"], "setup": s["setup_label"],
                        "side": s["side"], "score": s["score"],
                        "entry": s["trade"]["entry"], "stop": s["trade"]["stop_loss"],
                        "t1": s["trade"]["target_1"], "rr": s["trade"]["risk_reward"],
                        "metrics": s["metrics"],
                    }
                    for s in suggestions[:8]
                ],
            }
            resp = client.chat.completions.create(
                model=OPENAI_MODEL,
                temperature=0.4,
                max_tokens=900,
                messages=[
                    {"role": "system", "content": (
                        "You are an Indian equity intraday trading analyst writing a "
                        "concise daily briefing for a beginner day trader. Only use the "
                        "numbers provided — never invent prices or levels. Be direct, "
                        "practical, risk-aware. Reply ONLY with JSON: "
                        '{"bias":"BULLISH|BEARISH|NEUTRAL","regime":"...",'
                        '"summary":"3-4 sentences","key_points":["...4 bullets..."],'
                        '"trading_plan":"2-3 sentences actionable plan"}'
                    )},
                    {"role": "user", "content": json.dumps(payload)},
                ],
            )
            txt = resp.choices[0].message.content.strip()
            txt = txt.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
            result = json.loads(txt)
            result["source"] = OPENAI_MODEL
        except Exception as e:
            result = None
            print(f"[analyst] OpenAI failed, using fallback: {e}")

    if result is None:
        result = _fallback_analysis(indices, breadth, suggestions)

    _ai_cache["ts"] = time.time()
    _ai_cache["data"] = result
    return result
