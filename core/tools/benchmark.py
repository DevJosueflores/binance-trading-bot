"""Fast-reasoning benchmark: time strategy evaluation over many candles."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from binance_bot.market import synthetic_candles
from binance_bot.strategy import TrendStrategy


def main() -> int:
    candles = synthetic_candles(5_000)
    strategy = TrendStrategy()
    start = time.perf_counter()
    decisions = 0
    for i in range(300, len(candles)):
        strategy.evaluate(candles[max(0, i - 299): i + 1])
        decisions += 1
    elapsed = time.perf_counter() - start
    print(f"decisions={decisions} elapsed={elapsed:.3f}s "
          f"per_decision_ms={elapsed / decisions * 1000:.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
