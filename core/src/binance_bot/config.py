from __future__ import annotations

import math
import os
from dataclasses import dataclass


def _bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _float(name: str, default: float) -> float:
    raw = os.getenv(name)
    return default if raw is None or raw == "" else float(raw)


def _int(name: str, default: int) -> int:
    raw = os.getenv(name)
    return default if raw is None or raw == "" else int(raw)


@dataclass(frozen=True)
class BotConfig:
    """Runtime configuration.

    Safety defaults are deliberate: paper mode, testnet endpoints and live
    trading disabled. A Binance password is never part of this config.
    """

    mode: str = "paper"  # paper | testnet | live
    symbol: str = "BTCUSDT"
    interval: str = "1m"
    quote_currency: str = "USDT"
    starting_balance: float = 20.0
    # Default goal: grow 20 -> 200 USDT (paper). 0 disables the goal;
    # when set it must exceed starting_balance. Reaching it liquidates
    # any paper position and stops the engine.
    target_equity_usdt: float = 200.0
    max_position_usdt: float = 20.0
    risk_per_trade_pct: float = 1.0
    max_daily_loss_usdt: float = 2.0
    # Hard stop from starting_balance; 0 disables it.
    max_total_loss_usdt: float = 5.0
    max_drawdown_pct: float = 10.0
    max_trades_per_day: int = 20
    stop_loss_pct: float = 1.5
    take_profit_pct: float = 3.0
    cooldown_seconds: int = 300
    fee_pct: float = 0.1
    slippage_pct: float = 0.02
    allow_live: bool = False
    use_testnet: bool = True
    api_key: str = ""
    api_secret: str = ""

    @classmethod
    def from_env(cls) -> "BotConfig":
        return cls(
            mode=os.getenv("BINANCE_BOT_MODE", "paper").strip().lower(),
            symbol=os.getenv("BINANCE_BOT_SYMBOL", "BTCUSDT").strip().upper(),
            interval=os.getenv("BINANCE_BOT_INTERVAL", "1m").strip(),
            starting_balance=_float("BINANCE_BOT_STARTING_BALANCE", 20.0),
            target_equity_usdt=_float("BINANCE_BOT_TARGET_EQUITY_USDT", 200.0),
            max_position_usdt=_float("BINANCE_BOT_MAX_POSITION_USDT", 20.0),
            risk_per_trade_pct=_float("BINANCE_BOT_RISK_PER_TRADE_PCT", 1.0),
            max_daily_loss_usdt=_float("BINANCE_BOT_MAX_DAILY_LOSS_USDT", 2.0),
            max_total_loss_usdt=_float("BINANCE_BOT_MAX_TOTAL_LOSS_USDT", 5.0),
            max_drawdown_pct=_float("BINANCE_BOT_MAX_DRAWDOWN_PCT", 10.0),
            max_trades_per_day=_int("BINANCE_BOT_MAX_TRADES_PER_DAY", 20),
            stop_loss_pct=_float("BINANCE_BOT_STOP_LOSS_PCT", 1.5),
            take_profit_pct=_float("BINANCE_BOT_TAKE_PROFIT_PCT", 3.0),
            cooldown_seconds=_int("BINANCE_BOT_COOLDOWN_SECONDS", 300),
            fee_pct=_float("BINANCE_BOT_FEE_PCT", 0.1),
            slippage_pct=_float("BINANCE_BOT_SLIPPAGE_PCT", 0.02),
            allow_live=_bool(os.getenv("BINANCE_BOT_ALLOW_LIVE"), False),
            use_testnet=_bool(os.getenv("BINANCE_BOT_USE_TESTNET"), True),
            api_key=os.getenv("BINANCE_API_KEY", ""),
            api_secret=os.getenv("BINANCE_API_SECRET", ""),
        )

    def validate(self) -> list[str]:
        errors: list[str] = []
        if self.mode not in {"paper", "testnet", "live"}:
            errors.append("BINANCE_BOT_MODE must be paper, testnet or live")
        for name in ("starting_balance", "target_equity_usdt",
                     "max_total_loss_usdt", "max_drawdown_pct"):
            if not math.isfinite(getattr(self, name)):
                errors.append(f"{name} must be finite")
        if self.starting_balance <= 0:
            errors.append("starting_balance must be positive")
        if self.target_equity_usdt < 0:
            errors.append("target_equity_usdt cannot be negative")
        elif 0 < self.target_equity_usdt <= self.starting_balance:
            errors.append("target_equity_usdt must exceed starting_balance")
        if self.max_total_loss_usdt < 0:
            errors.append("max_total_loss_usdt cannot be negative")
        elif self.max_total_loss_usdt >= self.starting_balance > 0:
            errors.append("max_total_loss_usdt must be below starting_balance")
        if not 0 < self.max_drawdown_pct <= 100:
            errors.append("max_drawdown_pct must be between 0 and 100")
        if self.max_position_usdt <= 0:
            errors.append("max_position_usdt must be positive")
        if not 0 < self.risk_per_trade_pct <= 5:
            errors.append("risk_per_trade_pct must be between 0 and 5")
        if self.max_daily_loss_usdt <= 0:
            errors.append("max_daily_loss_usdt must be positive")
        if self.stop_loss_pct <= 0 or self.take_profit_pct <= 0:
            errors.append("stop loss and take profit must be positive")
        if self.mode in {"testnet", "live"} and not (self.api_key and self.api_secret):
            errors.append("API key/secret are required outside paper mode")
        if self.mode == "live":
            if not self.allow_live:
                errors.append("live mode requires BINANCE_BOT_ALLOW_LIVE=true")
            if self.use_testnet:
                errors.append("live mode cannot use testnet endpoints")
        if self.mode == "testnet" and not self.use_testnet:
            errors.append("testnet mode requires BINANCE_BOT_USE_TESTNET=true")
        return errors

    @property
    def base_url(self) -> str:
        return (
            "https://testnet.binance.vision"
            if self.use_testnet
            else "https://api.binance.com"
        )

    def public_status(self) -> dict:
        """Status safe for the dashboard: never exposes the secret."""
        return {
            "mode": self.mode,
            "symbol": self.symbol,
            "interval": self.interval,
            "use_testnet": self.use_testnet,
            "allow_live": self.allow_live,
            "api_key_configured": bool(self.api_key),
            "api_key_hint": (self.api_key[:4] + "…" + self.api_key[-4:])
            if len(self.api_key) >= 8
            else "",
            "starting_balance": self.starting_balance,
            "target_equity_usdt": self.target_equity_usdt,
            "max_position_usdt": self.max_position_usdt,
            "risk_per_trade_pct": self.risk_per_trade_pct,
            "max_daily_loss_usdt": self.max_daily_loss_usdt,
            "max_total_loss_usdt": self.max_total_loss_usdt,
            "max_drawdown_pct": self.max_drawdown_pct,
            "max_trades_per_day": self.max_trades_per_day,
            "stop_loss_pct": self.stop_loss_pct,
            "take_profit_pct": self.take_profit_pct,
            "cooldown_seconds": self.cooldown_seconds,
        }
