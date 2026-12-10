from __future__ import annotations

import time
from dataclasses import dataclass, field

from .config import BotConfig


@dataclass
class RiskManager:
    config: BotConfig
    day: str = field(default_factory=lambda: time.strftime("%Y-%m-%d"))
    realized_pnl_today: float = 0.0
    trades_today: int = 0
    peak_equity: float = 0.0
    last_trade_at: float = 0.0
    kill_switch: bool = False

    def _roll_day(self) -> None:
        today = time.strftime("%Y-%m-%d")
        if today != self.day:
            self.day = today
            self.realized_pnl_today = 0.0
            self.trades_today = 0

    def position_size_usdt(self, equity: float, stop_pct: float | None = None) -> float:
        """Cap exposure by both absolute limit and risk-per-trade budget."""
        risk_budget = equity * (self.config.risk_per_trade_pct / 100)
        # If stop loss hits, loss ≈ size * stop%. Solve size from risk budget.
        stop_fraction = (stop_pct or self.config.stop_loss_pct) / 100
        size_from_risk = risk_budget / stop_fraction if stop_fraction else 0.0
        return max(0.0, min(self.config.max_position_usdt, size_from_risk, equity))

    def can_open(self, equity: float, now: float | None = None) -> tuple[bool, str]:
        self._roll_day()
        now = time.time() if now is None else now
        if self.kill_switch:
            return False, "kill switch active"
        if self.realized_pnl_today <= -abs(self.config.max_daily_loss_usdt):
            return False, "daily loss limit reached"
        if self.trades_today >= self.config.max_trades_per_day:
            return False, "daily trade limit reached"
        if self.peak_equity > 0:
            drawdown = (self.peak_equity - equity) / self.peak_equity * 100
            if drawdown >= self.config.max_drawdown_pct:
                return False, f"max drawdown reached ({drawdown:.2f}%)"
        if now - self.last_trade_at < self.config.cooldown_seconds:
            return False, "cooldown between trades"
        if equity <= 0:
            return False, "no equity available"
        return True, "ok"

    def record_trade(self, realized_pnl: float = 0.0, now: float | None = None) -> None:
        self._roll_day()
        self.trades_today += 1
        self.realized_pnl_today += realized_pnl
        self.last_trade_at = time.time() if now is None else now

    def observe_equity(self, equity: float) -> None:
        self.peak_equity = max(self.peak_equity, equity)

    def exit_reason(self, entry_price: float, price: float) -> str | None:
        if entry_price <= 0:
            return None
        change_pct = (price - entry_price) / entry_price * 100
        if change_pct <= -self.config.stop_loss_pct:
            return f"stop loss ({change_pct:.2f}%)"
        if change_pct >= self.config.take_profit_pct:
            return f"take profit ({change_pct:.2f}%)"
        return None

    def status(self) -> dict:
        self._roll_day()
        return {
            "kill_switch": self.kill_switch,
            "realized_pnl_today": round(self.realized_pnl_today, 4),
            "trades_today": self.trades_today,
            "peak_equity": round(self.peak_equity, 4),
        }
