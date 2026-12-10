from __future__ import annotations

from dataclasses import dataclass, field

from .analysis import aggregate, atr_series, ema_series, read_chart, trade_plan
from .analysis import rsi as _rsi


@dataclass(frozen=True)
class Candle:
    open_time: int
    open: float
    high: float
    low: float
    close: float
    volume: float = 0.0


@dataclass(frozen=True)
class Signal:
    action: str  # BUY | SELL | HOLD
    confidence: float
    price: float
    reasons: list[str] = field(default_factory=list)
    indicators: dict = field(default_factory=dict)
    score: float = 0.0
    regime: str = "range"
    components: dict = field(default_factory=dict)
    plan: dict = field(default_factory=dict)
    waiting_for: list[str] = field(default_factory=list)


def ema(values, period):
    return ema_series(values, period)


def rsi(values, period=14):
    return _rsi(values, period)


def atr(candles, period=14):
    series = atr_series(candles, period)
    return series[-1] if series else 0.0


class TrendStrategy:
    """Senior-trader confluence strategy (paper-first, explainable).

    Structure (HH/HL vs LH/LL, break of structure), support/resistance
    location, EMA alignment weighted by ADX, momentum (RSI/MACD/ROC/
    divergence), volume + candle confirmation, volatility regime and a
    higher-timeframe filter (resampled x5). Entry needs confluence score
    plus reward:risk to resistance and refuses to chase extended price.
    Exit on structure/momentum breakdown or resistance rejection.
    Rule-based transparency — no profit promise.
    """

    ENTRY_SCORE = 30.0
    EXIT_SCORE = -12.0
    MIN_REWARD_RISK = 1.5

    def __init__(self, fast=9, slow=21, rsi_period=14, htf_factor=5):
        self.fast, self.slow, self.rsi_period = fast, slow, rsi_period
        self.htf_factor = htf_factor

    def evaluate(self, candles, has_position=False):
        price = candles[-1].close if candles else 0.0
        if len(candles) < 55:
            return Signal("HOLD", 0.0, price,
                          ["not enough candles for a senior chart read"],
                          waiting_for=["at least 55 candles"])
        read = read_chart(candles)
        plan = trade_plan(read, price)
        reasons = list(read.reasons)
        score = read.score

        htf = aggregate(candles, self.htf_factor)
        htf_read = read_chart(htf) if len(htf) >= 55 else None
        htf_score = htf_read.score if htf_read else 0.0
        if htf_read:
            reasons.append(f"higher timeframe x{self.htf_factor}: "
                           f"{htf_read.regime}, score {htf_score:+.0f}")
            score = round(0.75 * score + 0.25 * htf_score, 2)
        indicators = dict(read.indicators)
        indicators["htf_score"] = htf_score
        indicators["combined_score"] = score

        def hold(waiting, confidence=0.3):
            return Signal("HOLD", confidence, price, reasons, indicators,
                          score=score, regime=read.regime,
                          components=read.components, plan=plan,
                          waiting_for=waiting)

        if read.regime == "volatile":
            return hold(["volatility to normalize before risking capital"], 0.1)

        if has_position:
            exits = []
            if score <= self.EXIT_SCORE:
                exits.append(f"confluence collapsed (score {score:+.0f})")
            if read.structure == "LH/LL":
                exits.append("structure flipped to LH/LL")
            if read.indicators["rsi"] >= 80:
                exits.append("RSI >= 80, momentum exhausted")
            if read.components.get("candle", 0) <= -6:
                exits.append("rejection at resistance")
            if exits:
                return Signal("SELL", 0.75, price, reasons + exits, indicators,
                              score=score, regime=read.regime,
                              components=read.components, plan=plan)
            return hold(["exit trigger: structure break, momentum collapse "
                         "or resistance rejection"], 0.55)

        waiting = []
        if score < self.ENTRY_SCORE:
            waiting.append(f"confluence score >= {self.ENTRY_SCORE:.0f} "
                           f"(now {score:+.0f})")
        if plan["reward_risk"] < self.MIN_REWARD_RISK:
            waiting.append(f"reward:risk >= {self.MIN_REWARD_RISK} to "
                           f"resistance (now {plan['reward_risk']}) — entry "
                           "too close to resistance")
        extension = (price / indicators["ema_slow"] - 1) * 100 \
            if indicators["ema_slow"] else 0.0
        if extension > max(3 * indicators["atr_pct"], 2.5):
            waiting.append(f"pullback toward EMA21 (price extended "
                           f"{extension:.1f}% above it — do not chase)")
        if htf_read and htf_score < -25:
            waiting.append("higher timeframe to stop being strongly bearish")
        if read.regime == "downtrend":
            waiting.append("downtrend regime to end (structure shift)")
        if waiting:
            return hold(waiting, 0.35)

        confidence = min(0.92, 0.55 + score / 200)
        reasons.append(f"ENTRY confluence {score:+.0f}, plan stop "
                       f"{plan['stop_invalidation']:.4f} target "
                       f"{plan['target']:.4f} ({plan['target_source']}), "
                       f"R:R {plan['reward_risk']}")
        return Signal("BUY", round(confidence, 3), price, reasons, indicators,
                      score=score, regime=read.regime,
                      components=read.components, plan=plan)
