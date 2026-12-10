from __future__ import annotations

"""Operation profiles.

"Large operations" here means the engine is prepared to reason fast and
size positions from explicit caps — it is NOT a promise of profit and it
does not remove risk limits. Paper mode stays the default for every profile.
"""

PROFILES: dict[str, dict] = {
    "conservative": {
        "max_position_usdt": 50.0,
        "risk_per_trade_pct": 0.5,
        "max_daily_loss_usdt": 10.0,
        "max_trades_per_day": 10,
    },
    "balanced": {
        "max_position_usdt": 100.0,
        "risk_per_trade_pct": 1.0,
        "max_daily_loss_usdt": 20.0,
        "max_trades_per_day": 20,
    },
    "large": {
        # Prepared for larger notional, still hard-capped and paper-first.
        "max_position_usdt": 5_000.0,
        "risk_per_trade_pct": 1.0,
        "max_daily_loss_usdt": 250.0,
        "max_trades_per_day": 50,
    },
}
