"""Senior-trader chart reading: structure, levels, momentum, volatility.

Pure, dependency-free and explainable. This is rule-based confluence
scoring — disciplined chart reasoning, not a profit promise and not a
claim of human experience. Every component returns its contribution so
the dashboard can show *why* the bot entered, exited, or waited.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Swing:
    index: int
    price: float
    kind: str  # "high" | "low"


@dataclass
class ChartRead:
    regime: str = "range"  # uptrend | downtrend | range | volatile
    structure: str = "unclear"  # HH/HL | LH/LL | mixed | unclear
    score: float = 0.0  # -100 (bearish) .. +100 (bullish)
    components: dict = field(default_factory=dict)
    support: float | None = None
    resistance: float | None = None
    reasons: list[str] = field(default_factory=list)
    waiting_for: list[str] = field(default_factory=list)
    indicators: dict = field(default_factory=dict)


def ema_series(values, period):
    if not values:
        return []
    k = 2 / (period + 1)
    out = [values[0]]
    for v in values[1:]:
        out.append(v * k + out[-1] * (1 - k))
    return out


def sma(values, period):
    return sum(values[-period:]) / min(period, len(values)) if values else 0.0


def rsi(values, period=14):
    if len(values) <= period:
        return 50.0
    gains = losses = 0.0
    for prev, cur in zip(values[-period - 1:-1], values[-period:]):
        d = cur - prev
        gains += max(d, 0.0)
        losses += max(-d, 0.0)
    if losses == 0:
        return 100.0 if gains > 0 else 50.0
    return 100 - 100 / (1 + (gains / period) / (losses / period))


def atr_series(candles, period=14):
    out = []
    for prev, cur in zip(candles[:-1], candles[1:]):
        out.append(max(cur.high - cur.low, abs(cur.high - prev.close),
                       abs(cur.low - prev.close)))
    if not out:
        return []
    # Wilder smoothing
    smoothed = [sum(out[:period]) / min(period, len(out))]
    for tr in out[period:]:
        smoothed.append((smoothed[-1] * (period - 1) + tr) / period)
    return smoothed


def adx(candles, period=14):
    """Wilder ADX: trend strength regardless of direction (0-100)."""
    if len(candles) < period * 2:
        return 0.0
    plus_dm, minus_dm, trs = [], [], []
    for prev, cur in zip(candles[:-1], candles[1:]):
        up, down = cur.high - prev.high, prev.low - cur.low
        plus_dm.append(up if up > down and up > 0 else 0.0)
        minus_dm.append(down if down > up and down > 0 else 0.0)
        trs.append(max(cur.high - cur.low, abs(cur.high - prev.close),
                       abs(cur.low - prev.close)))

    def wilder(vals):
        s = sum(vals[:period])
        out = [s]
        for v in vals[period:]:
            s = s - s / period + v
            out.append(s)
        return out

    tr_s, p_s, m_s = wilder(trs), wilder(plus_dm), wilder(minus_dm)
    dx = []
    for tr, p, m in zip(tr_s, p_s, m_s):
        if tr == 0:
            continue
        pdi, mdi = 100 * p / tr, 100 * m / tr
        dx.append(100 * abs(pdi - mdi) / (pdi + mdi) if pdi + mdi else 0.0)
    return sum(dx[-period:]) / min(period, len(dx)) if dx else 0.0


def macd_hist(closes):
    if len(closes) < 35:
        return 0.0, 0.0
    fast, slow = ema_series(closes, 12), ema_series(closes, 26)
    line = [f - s for f, s in zip(fast, slow)]
    signal = ema_series(line, 9)
    hist = [a - b for a, b in zip(line, signal)]
    return hist[-1], hist[-2] if len(hist) > 1 else 0.0


def swings(candles, wing=3):
    highs, lows = [], []
    for i in range(wing, len(candles) - wing):
        window = candles[i - wing:i + wing + 1]
        if candles[i].high == max(c.high for c in window):
            highs.append(Swing(i, candles[i].high, "high"))
        if candles[i].low == min(c.low for c in window):
            lows.append(Swing(i, candles[i].low, "low"))
    return highs, lows


def _cluster_levels(points, price, tolerance_pct=0.35):
    """Cluster swing prices into levels; return (level, touches) sorted."""
    clusters = []
    for p in sorted(points):
        if clusters and abs(p - clusters[-1][0]) / price * 100 <= tolerance_pct:
            lvl, n = clusters[-1]
            clusters[-1] = ((lvl * n + p) / (n + 1), n + 1)
        else:
            clusters.append((p, 1))
    return clusters


def nearest_levels(candles, price):
    highs, lows = swings(candles)
    supports = [(l, n) for l, n in _cluster_levels([s.price for s in lows], price)
                if l < price]
    resistances = [(l, n) for l, n in
                   _cluster_levels([s.price for s in highs], price) if l > price]
    support = max(supports, key=lambda x: x[0]) if supports else None
    resistance = min(resistances, key=lambda x: x[0]) if resistances else None
    return support, resistance, highs, lows


def aggregate(candles, factor):
    """Resample base candles into a higher timeframe (multi-timeframe)."""
    if factor <= 1:
        return list(candles)
    out = []
    usable = candles[:len(candles) // factor * factor]
    for i in range(0, len(usable), factor):
        chunk = usable[i:i + factor]
        out.append(type(chunk[0])(
            open_time=chunk[0].open_time, open=chunk[0].open,
            high=max(c.high for c in chunk), low=min(c.low for c in chunk),
            close=chunk[-1].close, volume=sum(c.volume for c in chunk)))
    return out


def read_chart(candles) -> ChartRead:
    read = ChartRead()
    if len(candles) < 55:
        read.waiting_for.append("more candles for a reliable chart read")
        return read
    closes = [c.close for c in candles]
    price = closes[-1]
    e9, e21, e50 = (ema_series(closes, p) for p in (9, 21, 50))
    atrs = atr_series(candles)
    atr_now = atrs[-1] if atrs else 0.0
    atr_pct = atr_now / price * 100 if price else 0.0
    atr_median = sorted(atrs)[len(atrs) // 2] if atrs else atr_now
    vol_ratio = atr_now / atr_median if atr_median else 1.0
    rsi_now = rsi(closes)
    hist, hist_prev = macd_hist(closes)
    adx_now = adx(candles)
    roc = (closes[-1] / closes[-11] - 1) * 100 if len(closes) > 11 else 0.0
    volumes = [c.volume for c in candles]
    vol_avg = sma(volumes[:-1], 20) if len(volumes) > 21 else 0.0
    vol_spike = volumes[-1] / vol_avg if vol_avg else 1.0
    support, resistance, highs, lows = nearest_levels(candles, price)
    read.support = support[0] if support else None
    read.resistance = resistance[0] if resistance else None

    comp = {}

    # --- Market structure: HH/HL (bullish) vs LH/LL (bearish) + BOS ---
    structure_score = 0.0
    if len(highs) >= 2 and len(lows) >= 2:
        hh, hl = highs[-1].price > highs[-2].price, lows[-1].price > lows[-2].price
        lh, ll = highs[-1].price < highs[-2].price, lows[-1].price < lows[-2].price
        if hh and hl:
            read.structure, structure_score = "HH/HL", 18.0
            read.reasons.append("structure HH/HL (higher highs, higher lows)")
        elif lh and ll:
            read.structure, structure_score = "LH/LL", -18.0
            read.reasons.append("structure LH/LL (lower highs, lower lows)")
        elif highs[-1].price > highs[0].price and lows[-1].price > lows[0].price:
            read.structure, structure_score = "HH/HL", 12.0
            read.reasons.append("swing highs/lows rising overall (HH/HL tendency)")
        elif highs[-1].price < highs[0].price and lows[-1].price < lows[0].price:
            read.structure, structure_score = "LH/LL", -12.0
            read.reasons.append("swing highs/lows falling overall (LH/LL tendency)")
        else:
            read.structure, structure_score = "mixed", 4.0 if hh or hl else -4.0
            read.reasons.append("mixed structure (no clean HH/HL or LH/LL)")
        if highs and price > highs[-1].price:
            structure_score += 8
            read.reasons.append("break of structure: close above last swing high")
        if lows and price < lows[-1].price:
            structure_score -= 8
            read.reasons.append("break of structure: close below last swing low")
    comp["structure"] = structure_score

    # --- Trend: EMA alignment + slope, weighted by ADX strength ---
    aligned_up = e9[-1] > e21[-1] > e50[-1]
    aligned_down = e9[-1] < e21[-1] < e50[-1]
    slope_pct = (e21[-1] / e21[-6] - 1) * 100 if len(e21) > 6 else 0.0
    strength = min(adx_now / 40, 1.0)  # ADX>=40 = strong trend
    trend = (16 if aligned_up else -16 if aligned_down else
             6 if e9[-1] > e21[-1] else -6)
    trend = trend * (0.45 + 0.55 * strength) + max(-6, min(6, slope_pct * 8))
    comp["trend"] = round(trend, 2)
    if aligned_up:
        read.reasons.append(f"EMA 9>21>50 aligned up (ADX {adx_now:.0f})")
    elif aligned_down:
        read.reasons.append(f"EMA 9<21<50 aligned down (ADX {adx_now:.0f})")
    else:
        read.reasons.append(f"EMAs not aligned (ADX {adx_now:.0f}) — range risk")

    # --- Momentum: RSI zone, MACD histogram turn, ROC, divergence ---
    momentum = 0.0
    if 50 <= rsi_now <= 68:
        momentum += 8
        read.reasons.append(f"RSI {rsi_now:.0f} in healthy momentum zone")
    elif rsi_now > 75:
        momentum -= 8
        read.reasons.append(f"RSI {rsi_now:.0f} overbought — chasing risk")
    elif rsi_now < 35:
        rsi_prev = rsi(closes[:-3]) if len(closes) > 20 else rsi_now
        if aligned_up and rsi_now > rsi_prev:
            momentum += 6
            read.reasons.append(
                f"RSI {rsi_now:.0f} recovering from pullback in uptrend")
        else:
            momentum -= 6
            read.reasons.append(f"RSI {rsi_now:.0f} weak")
    if hist > 0 and hist > hist_prev:
        momentum += 7
        read.reasons.append("MACD histogram positive and expanding")
    elif hist < 0 and hist < hist_prev:
        momentum -= 7
        read.reasons.append("MACD histogram negative and expanding")
    momentum += max(-6, min(6, roc * 1.5))
    # Bearish divergence: price HH while RSI makes lower high (approx.)
    if len(highs) >= 2 and highs[-1].price > highs[-2].price:
        rsi_then = rsi(closes[:highs[-2].index + 1])
        rsi_at_high = rsi(closes[:highs[-1].index + 1])
        if rsi_at_high < rsi_then - 3:
            momentum -= 8
            read.reasons.append("bearish RSI divergence at swing high")
    comp["momentum"] = round(momentum, 2)

    # --- Location: distance to support/resistance (where, not just what) ---
    location = 0.0
    dist_sup = (price - read.support) / price * 100 if read.support else None
    dist_res = (read.resistance - price) / price * 100 if read.resistance else None
    if dist_sup is not None and dist_sup <= max(atr_pct, 0.4):
        location += 10
        read.reasons.append(
            f"price at support {read.support:.4f} ({support[1]} touches)")
    if dist_res is not None and dist_res <= max(atr_pct, 0.4):
        location -= 10
        read.reasons.append(
            f"price into resistance {read.resistance:.4f} "
            f"({resistance[1]} touches) — poor entry location")
    # Room to run: reward space vs ATR noise
    if dist_res is not None and atr_pct:
        room_r = dist_res / max(atr_pct * 1.5, 0.01)
        location += max(-6, min(6, (room_r - 1.5) * 3))
    comp["location"] = round(location, 2)

    # --- Volume confirmation ---
    volume_score = 0.0
    last = candles[-1]
    bullish_candle = last.close > last.open
    if vol_spike >= 1.5 and bullish_candle:
        volume_score += 7
        read.reasons.append(f"volume {vol_spike:.1f}x average on up candle")
    elif vol_spike >= 1.5 and not bullish_candle:
        volume_score -= 7
        read.reasons.append(f"volume {vol_spike:.1f}x average on down candle")
    comp["volume"] = volume_score

    # --- Candle confirmation at the decision point ---
    candle_score = 0.0
    prev = candles[-2]
    body = abs(last.close - last.open)
    lower_wick = min(last.open, last.close) - last.low
    upper_wick = last.high - max(last.open, last.close)
    if (bullish_candle and prev.close < prev.open
            and last.close > prev.open and last.open < prev.close):
        candle_score += 8
        read.reasons.append("bullish engulfing confirmation candle")
    if body > 0 and lower_wick > 2 * body and dist_sup is not None \
            and dist_sup <= max(atr_pct * 1.5, 0.6):
        candle_score += 6
        read.reasons.append("rejection wick at support (buyers defended)")
    if body > 0 and upper_wick > 2 * body and dist_res is not None \
            and dist_res <= max(atr_pct * 1.5, 0.6):
        candle_score -= 6
        read.reasons.append("rejection wick at resistance (sellers defended)")
    comp["candle"] = candle_score

    # --- Volatility regime ---
    if atr_pct > 5 or vol_ratio > 2.2:
        read.regime = "volatile"
        read.reasons.append(
            f"volatility extreme (ATR {atr_pct:.2f}%, {vol_ratio:.1f}x median)")
    elif aligned_up and adx_now >= 20:
        read.regime = "uptrend"
    elif aligned_down and adx_now >= 20:
        read.regime = "downtrend"
    else:
        read.regime = "range"
    comp["volatility"] = -10.0 if read.regime == "volatile" else 0.0

    read.components = comp
    read.score = round(max(-100.0, min(100.0, sum(comp.values()))), 2)
    read.indicators = {
        "ema_fast": round(e9[-1], 8), "ema_slow": round(e21[-1], 8),
        "ema_50": round(e50[-1], 8), "rsi": round(rsi_now, 2),
        "atr": round(atr_now, 8), "atr_pct": round(atr_pct, 4),
        "adx": round(adx_now, 2), "macd_hist": round(hist, 8),
        "roc_10_pct": round(roc, 4), "volume_ratio": round(vol_spike, 3),
        "support": round(read.support, 8) if read.support else None,
        "resistance": round(read.resistance, 8) if read.resistance else None,
        "structure": read.structure, "regime": read.regime,
        "score": read.score,
    }
    return read


def trade_plan(read: ChartRead, price: float) -> dict:
    """Entry / invalidation / target / R:R from structure, not fixed %."""
    atr_pct = read.indicators.get("atr_pct", 0) / 100
    atr_abs = price * atr_pct
    # Invalidation: below support (with buffer) or 1.5 ATR, whichever nearer
    # but never so tight that normal noise stops the trade out.
    candidates = [price - 1.5 * atr_abs]
    if read.support and read.support < price:
        candidates.append(read.support - 0.5 * atr_abs)
    stop = max(candidates)
    stop = min(stop, price - 0.8 * atr_abs) if atr_abs else price * 0.985
    risk = price - stop
    target = read.resistance if read.resistance and read.resistance > price \
        else price + 2 * risk
    # If resistance is too close, plan to it honestly (low R:R blocks entry).
    reward = target - price
    rr = reward / risk if risk > 0 else 0.0
    return {
        "entry": round(price, 8),
        "stop_invalidation": round(stop, 8),
        "target": round(target, 8),
        "risk_pct": round(risk / price * 100, 4) if price else 0.0,
        "reward_risk": round(rr, 3),
        "target_source": "resistance" if read.resistance
        and read.resistance > price else "2R projection",
    }
