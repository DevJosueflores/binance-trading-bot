from __future__ import annotations

import threading
import time
from dataclasses import asdict, replace

from .config import BotConfig
from .goal import GoalTracker
from .market import fetch_candles
from .paper import PaperBroker
from .risk import RiskManager
from .strategy import Candle, TrendStrategy


class TradingEngine:
    """Paper-trading engine. Live order routing stays disabled by design
    until the owner explicitly enables it after testnet validation."""

    def __init__(self, config: BotConfig | None = None):
        self.config = config or BotConfig.from_env()
        errors = self.config.validate()
        if errors:
            raise ValueError("; ".join(errors))
        self.strategy = TrendStrategy()
        self.risk = RiskManager(self.config)
        self.goal = GoalTracker(self.config)
        self.broker = PaperBroker(
            symbol=self.config.symbol,
            cash=self.config.starting_balance,
            fee_pct=self.config.fee_pct,
            slippage_pct=self.config.slippage_pct,
            ledger_path="data/paper-trades.jsonl",
        )
        self.running = False
        self.last_tick_ms: float = 0.0
        self.ticks: int = 0
        self.last_signal: dict = {}
        self.last_price: float = 0.0
        self.data_source: str = "not-started"
        self.log: list[str] = []
        self.history: list[dict] = []
        self._record_history(0.0)
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()

    def _note(self, message: str) -> None:
        self.log.append(f"{time.strftime('%H:%M:%S')} {message}")
        self.log = self.log[-100:]

    def _record_history(self, price: float) -> None:
        """Append one live chart point (equity + price), capped."""
        equity = self.broker.equity(price) if price else self.broker.cash
        goal = self.goal.status(equity)
        self.history.append({
            "t": int(time.time()),
            "price": round(price, 6),
            "equity": round(equity, 4),
            "pnl_usdt": goal["pnl_usdt"],
            "progress_pct": goal["progress_pct"],
        })
        self.history = self.history[-120:]

    def _chart_status(self) -> dict:
        equity = (self.broker.equity(self.last_price)
                  if self.last_price else self.broker.cash)
        goal = self.goal.status(equity)
        pnl = goal["pnl_usdt"]
        start = self.config.starting_balance
        return {
            "points": list(self.history),
            "pnl_usdt": pnl,
            "pnl_pct": round(pnl / start * 100, 2) if start else 0.0,
            "positive": pnl > 0,
            "progress_pct": goal["progress_pct"],
            "current_equity": goal["current_equity"],
            "target_equity_usdt": goal["target_equity_usdt"],
        }

    def _check_goal(self, price: float) -> bool:
        """Liquidate + stop on target/hard safeguards. True if terminal."""
        equity = self.broker.equity(price)
        self.risk.observe_equity(equity)
        was_terminal = self.goal.terminal
        self.goal.evaluate(equity, self.risk.realized_pnl_today)
        if not self.goal.terminal:
            return False
        if self.broker.has_position and price > 0:
            trade = self.broker.sell(price, self.goal.reason)
            self.risk.record_trade(trade.realized_pnl)
            self._note(f"SELL goal-stop pnl={trade.realized_pnl:.2f}")
        self.running = False
        self._stop.set()
        if not was_terminal:
            self._note(f"GOAL {self.goal.state}: {self.goal.reason} — engine stopped")
        return True

    def reconfigure_goal(self, starting_balance: float,
                         target_equity_usdt: float,
                         max_total_loss_usdt: float | None = None,
                         max_drawdown_pct: float | None = None) -> dict:
        """Apply start/target safeguards and reset the paper account."""
        updates = {"starting_balance": float(starting_balance),
                   "target_equity_usdt": float(target_equity_usdt)}
        if max_total_loss_usdt is not None:
            updates["max_total_loss_usdt"] = float(max_total_loss_usdt)
        if max_drawdown_pct is not None:
            updates["max_drawdown_pct"] = float(max_drawdown_pct)
        config = replace(self.config, **updates)
        errors = config.validate()
        if errors:
            raise ValueError("; ".join(errors))
        self.stop()
        self.config = config
        self.risk = RiskManager(config)
        self.goal = GoalTracker(config)
        self.broker = PaperBroker(
            symbol=config.symbol, cash=config.starting_balance,
            fee_pct=config.fee_pct, slippage_pct=config.slippage_pct,
            ledger_path="data/paper-trades.jsonl")
        self.ticks = 0
        self.last_signal = {}
        self.last_price = 0.0
        self.history = []
        self._record_history(0.0)
        self._note(f"paper reset: start {config.starting_balance:.2f} -> "
                   f"target {config.target_equity_usdt:.2f} USDT")
        return self.status()

    def tick(self, candles: list[Candle] | None = None) -> dict:
        started = time.perf_counter()
        self.ticks += 1
        try:
            result = self._tick(candles)
            if self.last_price:
                self._record_history(self.last_price)
                result = self.status()
        finally:
            self.last_tick_ms = round((time.perf_counter() - started) * 1000, 3)
        result["ticks"] = self.ticks
        result["last_tick_ms"] = self.last_tick_ms
        return result

    def _tick(self, candles: list[Candle] | None = None) -> dict:
        if candles is None:
            candles, self.data_source = fetch_candles(self.config)
        if not candles:
            return self.status()
        price = candles[-1].close
        self.last_price = price
        if self._check_goal(price):
            return self.status()
        equity = self.broker.equity(price)
        self.risk.observe_equity(equity)

        # Risk exits first: stop loss / take profit override strategy.
        if self.broker.has_position:
            reason = self.risk.exit_reason(self.broker.entry_price, price)
            if reason:
                trade = self.broker.sell(price, reason)
                self.risk.record_trade(trade.realized_pnl)
                self._note(f"SELL {reason} pnl={trade.realized_pnl:.2f}")
                self._check_goal(price)
                return self.status()

        signal = self.strategy.evaluate(candles, self.broker.has_position)
        self.last_signal = asdict(signal)

        if signal.action == "BUY" and not self.broker.has_position:
            allowed, why = self.risk.can_open(equity)
            if not allowed:
                self._note(f"BUY blocked by risk: {why}")
            else:
                size = self.risk.position_size_usdt(equity, signal.plan.get('risk_pct'))
                if size > 0:
                    trade = self.broker.buy(price, size, "; ".join(signal.reasons))
                    self.risk.record_trade(0.0)
                    self._note(f"BUY paper {size:.2f} USDT @ {trade.price:.4f}")
        elif signal.action == "SELL" and self.broker.has_position:
            trade = self.broker.sell(price, "; ".join(signal.reasons))
            self.risk.record_trade(trade.realized_pnl)
            self._note(f"SELL paper pnl={trade.realized_pnl:.2f}")
        else:
            self._note(f"HOLD @ {price:.4f} ({'; '.join(signal.reasons)})")
        self._check_goal(price)
        return self.status()

    def backtest(self, candles: list[Candle]) -> dict:
        """Walk-forward paper backtest over the supplied candles."""
        broker = PaperBroker(
            symbol=self.config.symbol,
            cash=self.config.starting_balance,
            fee_pct=self.config.fee_pct,
            slippage_pct=self.config.slippage_pct,
        )
        risk = RiskManager(self.config)
        # Backtest ignores cooldown/day caps spacing but keeps size/stop rules.
        risk.config = BotConfig(
            **{**self.config.__dict__, "cooldown_seconds": 0,
               "max_trades_per_day": 10_000, "max_daily_loss_usdt": 1e12}
        )
        goal = GoalTracker(risk.config)
        stopped_at = None
        equity_curve: list[float] = []
        for i in range(60, len(candles)):
            window = candles[: i + 1]
            price = window[-1].close
            equity = broker.equity(price)
            risk.observe_equity(equity)
            goal.evaluate(equity, risk.realized_pnl_today)
            if goal.terminal:
                if broker.has_position:
                    trade = broker.sell(price, goal.reason)
                    risk.record_trade(trade.realized_pnl, now=float(i))
                equity_curve.append(broker.equity(price))
                stopped_at = i
                break
            if broker.has_position:
                reason = risk.exit_reason(broker.entry_price, price)
                if reason:
                    trade = broker.sell(price, reason)
                    risk.record_trade(trade.realized_pnl, now=float(i))
                    equity_curve.append(broker.equity(price))
                    goal.evaluate(broker.equity(price), risk.realized_pnl_today)
                    if goal.terminal:
                        stopped_at = i
                        break
                    continue
            signal = self.strategy.evaluate(window, broker.has_position)
            if signal.action == "BUY" and not broker.has_position:
                allowed, _ = risk.can_open(equity, now=float(i))
                if allowed:
                    size = risk.position_size_usdt(equity, signal.plan.get('risk_pct'))
                    if size > 0:
                        broker.buy(price, size, "; ".join(signal.reasons))
                        risk.record_trade(0.0, now=float(i))
            elif signal.action == "SELL" and broker.has_position:
                trade = broker.sell(price, "; ".join(signal.reasons))
                risk.record_trade(trade.realized_pnl, now=float(i))
            equity_curve.append(broker.equity(price))
            goal.evaluate(broker.equity(price), risk.realized_pnl_today)
            if goal.terminal:
                if broker.has_position:
                    trade = broker.sell(price, goal.reason)
                    risk.record_trade(trade.realized_pnl, now=float(i))
                stopped_at = i
                break
        final_price = candles[-1].close if candles else 0.0
        if broker.has_position:
            broker.sell(final_price, "backtest end")
        final_equity = broker.cash
        peak, max_dd = 0.0, 0.0
        for value in equity_curve:
            peak = max(peak, value)
            if peak:
                max_dd = max(max_dd, (peak - value) / peak * 100)
        sells = [t for t in broker.trades if t.side == "SELL"]
        wins = [t for t in sells if t.realized_pnl > 0]
        return {
            "starting_balance": self.config.starting_balance,
            "final_equity": round(final_equity, 4),
            "return_pct": round(
                (final_equity / self.config.starting_balance - 1) * 100, 4
            ) if self.config.starting_balance else 0.0,
            "trades": len(broker.trades),
            "closed_trades": len(sells),
            "win_rate_pct": round(len(wins) / len(sells) * 100, 2) if sells else 0.0,
            "max_drawdown_pct": round(max_dd, 4),
            "target_equity_usdt": self.config.target_equity_usdt,
            "goal_state": goal.state,
            "goal_reason": goal.reason,
            "stopped_at_index": stopped_at,
            "note": "Past/simulated performance does not guarantee future results.",
        }

    def start(self, interval_seconds: float = 60.0) -> None:
        if self.running:
            return
        if self.goal.terminal:
            self._note(f"start refused: goal is {self.goal.state} "
                       "(reconfigure/reset to run again)")
            return
        self.running = True
        self._stop.clear()

        def loop() -> None:
            while not self._stop.is_set():
                try:
                    self.tick()
                except Exception as exc:  # keep dashboard alive, surface error
                    self._note(f"tick error: {exc}")
                self._stop.wait(interval_seconds)

        self._thread = threading.Thread(target=loop, daemon=True)
        self._thread.start()
        self._note("paper engine started")

    def stop(self) -> None:
        self.running = False
        self._stop.set()
        self._note("engine stopped")

    def kill(self) -> None:
        self.risk.kill_switch = True
        self.stop()
        self._note("KILL SWITCH activated")

    def status(self) -> dict:
        return {
            "running": self.running,
            "ticks": self.ticks,
            "last_tick_ms": self.last_tick_ms,
            "mode": self.config.mode,
            "data_source": self.data_source,
            "last_price": self.last_price,
            "config": self.config.public_status(),
            "risk": self.risk.status(),
            "goal": self.goal.status(
                self.broker.equity(self.last_price) if self.last_price
                else self.broker.cash),
            "broker": self.broker.status(self.last_price),
            "chart": self._chart_status(),
            "last_signal": self.last_signal,
            "log": self.log[-30:],
            "warning": (
                "Paper/simulation by default. No real orders are placed. "
                "Never enter your Binance password here."
            ),
        }
