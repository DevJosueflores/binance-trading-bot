from __future__ import annotations

import math
import random

from .binance_client import BinanceClient
from .config import BotConfig
from .strategy import Candle


def synthetic_candles(count: int = 120, seed: int = 42) -> list[Candle]:
    """Deterministic offline demo feed (clearly synthetic, for paper/backtest)."""
    rng = random.Random(seed)
    price = 100.0
    candles: list[Candle] = []
    for i in range(count):
        drift = math.sin(i / 18) * 0.6 + 0.08
        open_price = price
        close = max(1.0, price + drift + rng.uniform(-0.7, 0.7))
        high = max(open_price, close) + rng.uniform(0, 0.4)
        low = min(open_price, close) - rng.uniform(0, 0.4)
        candles.append(Candle(i * 60_000, open_price, high, low, close, 1000.0))
        price = close
    return candles


def fetch_candles(config: BotConfig, limit: int = 300) -> tuple[list[Candle], str]:
    """Public Binance klines when reachable; synthetic fallback offline."""
    try:
        candles = BinanceClient(config).klines(config.symbol, config.interval, limit)
        if candles:
            return candles, "binance-public"
    except Exception:
        pass
    return synthetic_candles(limit), "synthetic-demo"
