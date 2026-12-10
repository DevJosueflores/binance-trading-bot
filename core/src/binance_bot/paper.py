from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass
class Trade:
    side: str
    symbol: str
    price: float
    quantity: float
    quote_amount: float
    fee: float
    reason: str
    timestamp: float = field(default_factory=time.time)
    realized_pnl: float = 0.0


@dataclass
class PaperBroker:
    """Simulated spot broker: fees + slippage, no real money, no API keys."""

    symbol: str = "BTCUSDT"
    cash: float = 1_000.0
    fee_pct: float = 0.1
    slippage_pct: float = 0.02
    quantity: float = 0.0
    entry_price: float = 0.0
    trades: list[Trade] = field(default_factory=list)
    ledger_path: str = ""

    @property
    def has_position(self) -> bool:
        return self.quantity > 0

    def equity(self, price: float) -> float:
        return self.cash + self.quantity * price

    def _log(self, trade: Trade) -> None:
        self.trades.append(trade)
        if self.ledger_path:
            path = Path(self.ledger_path)
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(asdict(trade)) + "\n")

    def buy(self, price: float, quote_amount: float, reason: str) -> Trade:
        if self.has_position:
            raise ValueError("position already open")
        quote_amount = min(quote_amount, self.cash)
        if quote_amount <= 0 or price <= 0:
            raise ValueError("invalid buy amount/price")
        exec_price = price * (1 + self.slippage_pct / 100)
        fee = quote_amount * self.fee_pct / 100
        quantity = (quote_amount - fee) / exec_price
        self.cash -= quote_amount
        self.quantity = quantity
        self.entry_price = exec_price
        trade = Trade("BUY", self.symbol, exec_price, quantity, quote_amount, fee, reason)
        self._log(trade)
        return trade

    def sell(self, price: float, reason: str) -> Trade:
        if not self.has_position:
            raise ValueError("no position to sell")
        exec_price = price * (1 - self.slippage_pct / 100)
        gross = self.quantity * exec_price
        fee = gross * self.fee_pct / 100
        proceeds = gross - fee
        cost_basis = self.quantity * self.entry_price
        pnl = proceeds - cost_basis
        trade = Trade(
            "SELL", self.symbol, exec_price, self.quantity, proceeds, fee, reason,
            realized_pnl=pnl,
        )
        self.cash += proceeds
        self.quantity = 0.0
        self.entry_price = 0.0
        self._log(trade)
        return trade

    def status(self, price: float = 0.0) -> dict:
        return {
            "cash": round(self.cash, 4),
            "quantity": self.quantity,
            "entry_price": self.entry_price,
            "has_position": self.has_position,
            "equity": round(self.equity(price), 4) if price else round(self.cash, 4),
            "trades": [asdict(t) for t in self.trades[-50:]],
        }
