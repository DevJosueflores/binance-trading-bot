from __future__ import annotations

from dataclasses import dataclass

from .config import BotConfig

ACTIVE = "active"
TARGET_REACHED = "target_reached"
LOSS_STOP = "loss_stop"
DAILY_LOSS_STOP = "daily_loss_stop"
DRAWDOWN_STOP = "drawdown_stop"
TERMINAL_STATES = {TARGET_REACHED, LOSS_STOP, DAILY_LOSS_STOP, DRAWDOWN_STOP}


@dataclass
class GoalTracker:
    """Equity goal + hard safeguards.

    The bot keeps operating (paper by default) until equity reaches
    ``target_equity_usdt``; the only earlier stops are the hard loss /
    daily-loss / drawdown safeguards. Terminal states are sticky: the
    engine liquidates any position, stops, and refuses new trades until
    the goal is reconfigured/reset.
    """

    config: BotConfig
    state: str = ACTIVE
    reason: str = ""
    peak_equity: float = 0.0

    def __post_init__(self) -> None:
        self.peak_equity = max(self.peak_equity, self.config.starting_balance)

    @property
    def terminal(self) -> bool:
        return self.state in TERMINAL_STATES

    def evaluate(self, equity: float, realized_pnl_today: float = 0.0) -> str:
        """Update peak and return the (possibly newly terminal) state."""
        self.peak_equity = max(self.peak_equity, equity)
        if self.terminal:
            return self.state
        cfg = self.config
        if cfg.target_equity_usdt > 0 and equity >= cfg.target_equity_usdt:
            self.state = TARGET_REACHED
            self.reason = (
                f"target equity reached: {equity:.2f} >= "
                f"{cfg.target_equity_usdt:.2f} USDT"
            )
        elif (cfg.max_total_loss_usdt > 0
              and equity <= cfg.starting_balance - cfg.max_total_loss_usdt):
            self.state = LOSS_STOP
            self.reason = (
                f"hard total-loss stop: equity {equity:.2f} <= "
                f"{cfg.starting_balance - cfg.max_total_loss_usdt:.2f} USDT"
            )
        elif realized_pnl_today <= -abs(cfg.max_daily_loss_usdt):
            self.state = DAILY_LOSS_STOP
            self.reason = (
                f"hard daily-loss stop: {realized_pnl_today:.2f} USDT today"
            )
        elif self.drawdown_pct(equity) >= cfg.max_drawdown_pct:
            self.state = DRAWDOWN_STOP
            self.reason = (
                f"hard drawdown stop: {self.drawdown_pct(equity):.2f}% "
                f">= {cfg.max_drawdown_pct:.2f}% from peak "
                f"{self.peak_equity:.2f} USDT"
            )
        return self.state

    def drawdown_pct(self, equity: float) -> float:
        if self.peak_equity <= 0:
            return 0.0
        return max(0.0, (self.peak_equity - equity) / self.peak_equity * 100)

    def status(self, equity: float) -> dict:
        cfg = self.config
        target = cfg.target_equity_usdt
        progress = None
        if target > cfg.starting_balance:
            progress = round(
                min(100.0, max(0.0, (equity - cfg.starting_balance)
                               / (target - cfg.starting_balance) * 100)), 2)
        return {
            "state": self.state,
            "terminal": self.terminal,
            "reason": self.reason,
            "starting_balance": cfg.starting_balance,
            "target_equity_usdt": target,
            "current_equity": round(equity, 4),
            "pnl_usdt": round(equity - cfg.starting_balance, 4),
            "remaining_usdt": round(max(0.0, target - equity), 4) if target else None,
            "progress_pct": progress,
            "peak_equity": round(self.peak_equity, 4),
            "drawdown_pct": round(self.drawdown_pct(equity), 4),
            "max_drawdown_pct": cfg.max_drawdown_pct,
            "max_total_loss_usdt": cfg.max_total_loss_usdt,
            "loss_floor_usdt": round(
                cfg.starting_balance - cfg.max_total_loss_usdt, 4)
            if cfg.max_total_loss_usdt > 0 else None,
            "max_daily_loss_usdt": cfg.max_daily_loss_usdt,
        }
