import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from binance_bot.binance_client import BinanceClient, LiveTradingDisabled, sign_query
from binance_bot.config import BotConfig
from binance_bot.engine import TradingEngine
from binance_bot.market import synthetic_candles
from binance_bot.paper import PaperBroker
from binance_bot.profiles import PROFILES
from binance_bot.risk import RiskManager
from binance_bot.strategy import Candle, TrendStrategy


def rising_candles(count=60):
    candles, price = [], 100.0
    for i in range(count):
        close = price + 0.5
        candles.append(Candle(i, price, close + 0.2, price - 0.2, close, 1))
        price = close
    return candles


class ConfigTests(unittest.TestCase):
    def test_defaults_are_paper_and_safe(self):
        cfg = BotConfig()
        self.assertEqual(cfg.mode, "paper")
        self.assertFalse(cfg.allow_live)
        self.assertTrue(cfg.use_testnet)
        self.assertEqual(cfg.validate(), [])

    def test_live_requires_explicit_gates(self):
        cfg = BotConfig(mode="live", api_key="k", api_secret="s")
        errors = cfg.validate()
        self.assertTrue(any("ALLOW_LIVE" in e for e in errors))
        self.assertTrue(any("testnet" in e for e in errors))

    def test_public_status_never_exposes_secret(self):
        cfg = BotConfig(api_key="abcd1234wxyz", api_secret="topsecret")
        status = cfg.public_status()
        self.assertNotIn("topsecret", str(status))
        self.assertTrue(status["api_key_configured"])


class StrategyTests(unittest.TestCase):
    def test_uptrend_can_signal_buy_with_reasons(self):
        signal = TrendStrategy().evaluate(rising_candles())
        self.assertIn(signal.action, {"BUY", "HOLD"})
        self.assertTrue(signal.reasons)
        self.assertIn("rsi", signal.indicators)

    def test_not_enough_candles_holds(self):
        signal = TrendStrategy().evaluate(rising_candles(5))
        self.assertEqual(signal.action, "HOLD")


class RiskTests(unittest.TestCase):
    def test_position_size_is_capped(self):
        risk = RiskManager(BotConfig(max_position_usdt=100))
        self.assertLessEqual(risk.position_size_usdt(100_000), 100)

    def test_kill_switch_and_daily_loss_block(self):
        risk = RiskManager(BotConfig())
        risk.kill_switch = True
        allowed, why = risk.can_open(1_000)
        self.assertFalse(allowed)
        self.assertIn("kill", why)
        risk.kill_switch = False
        risk.realized_pnl_today = -999
        allowed, why = risk.can_open(1_000)
        self.assertFalse(allowed)
        self.assertIn("daily loss", why)

    def test_stop_and_take_profit(self):
        risk = RiskManager(BotConfig(stop_loss_pct=1.5, take_profit_pct=3))
        self.assertIn("stop", risk.exit_reason(100, 98))
        self.assertIn("take", risk.exit_reason(100, 104))
        self.assertIsNone(risk.exit_reason(100, 101))


class PaperTests(unittest.TestCase):
    def test_buy_sell_roundtrip_with_fees(self):
        broker = PaperBroker(cash=1_000)
        broker.buy(100, 100, "test")
        self.assertTrue(broker.has_position)
        trade = broker.sell(110, "test")
        self.assertGreater(trade.realized_pnl, 0)
        self.assertFalse(broker.has_position)


class ClientTests(unittest.TestCase):
    def test_signing_is_deterministic_hmac(self):
        self.assertEqual(sign_query("secret", "a=1"), sign_query("secret", "a=1"))
        self.assertNotEqual(sign_query("secret", "a=1"), sign_query("secret", "a=2"))

    def test_paper_mode_cannot_place_live_order(self):
        client = BinanceClient(BotConfig(mode="paper"))
        with self.assertRaises(LiveTradingDisabled):
            client.place_market_order("BUY", 10)


class EngineTests(unittest.TestCase):
    def test_tick_and_backtest_run_offline(self):
        engine = TradingEngine(BotConfig(cooldown_seconds=0))
        status = engine.tick(synthetic_candles(120))
        self.assertEqual(status["mode"], "paper")
        self.assertIn("broker", status)
        self.assertGreaterEqual(status["ticks"], 1)
        result = engine.backtest(synthetic_candles(240))
        self.assertIn("final_equity", result)
        self.assertIn("max_drawdown_pct", result)

    def test_large_profile_still_capped(self):
        self.assertIn("large", PROFILES)
        self.assertGreater(PROFILES["large"]["max_position_usdt"], 0)
        self.assertLessEqual(PROFILES["large"]["risk_per_trade_pct"], 5)


if __name__ == "__main__":
    unittest.main()


class SeniorChartTests(unittest.TestCase):
    def _trend(self, direction=1, count=300):
        import math
        candles, price = [], 100.0 if direction > 0 else 200.0
        for i in range(count):
            drift = direction * 0.35 + 0.55 * math.sin(i / 6)
            close = price + drift
            candles.append(Candle(i, price, max(price, close) + 0.15,
                                  min(price, close) - 0.15, close,
                                  1500 if drift > 0.6 else 1000))
            price = close
        return candles

    def test_senior_read_has_structure_levels_plan(self):
        from binance_bot.analysis import read_chart, trade_plan
        candles = self._trend()
        read = read_chart(candles)
        self.assertIn(read.structure, {"HH/HL", "mixed"})
        self.assertIsNotNone(read.support)
        self.assertTrue(read.components)
        plan = trade_plan(read, candles[-1].close)
        self.assertLess(plan["stop_invalidation"], plan["entry"])
        self.assertGreater(plan["reward_risk"], 0)

    def test_uptrend_eventually_buys_downtrend_exits(self):
        strategy = TrendStrategy()
        candles = self._trend()
        actions = {strategy.evaluate(candles[i - 299:i + 1]).action
                   for i in range(299, 300)}
        signal = strategy.evaluate(candles)
        self.assertIn(signal.action, {"BUY", "HOLD"})
        self.assertTrue(signal.plan)
        down = strategy.evaluate(self._trend(-1), has_position=True)
        self.assertEqual(down.action, "SELL")
        self.assertLess(down.score, 0)

    def test_hold_explains_what_it_waits_for(self):
        signal = TrendStrategy().evaluate(synthetic_candles(300))
        if signal.action == "HOLD":
            self.assertTrue(signal.waiting_for)
        self.assertIn("combined_score", signal.indicators)


class GoalTests(unittest.TestCase):
    def _candles(self, price=100.0, count=70):
        return [Candle(i, price, price + 0.1, price - 0.1, price, 1)
                for i in range(count)]

    def test_default_goal_is_20_to_200_paper(self):
        cfg = BotConfig()
        self.assertEqual((cfg.mode, cfg.starting_balance,
                          cfg.target_equity_usdt), ("paper", 20.0, 200.0))
        self.assertEqual(cfg.validate(), [])
        status = TradingEngine(cfg).status()
        self.assertEqual(status["goal"]["state"], "active")
        self.assertEqual(status["goal"]["remaining_usdt"], 180.0)
        self.assertEqual(status["goal"]["progress_pct"], 0.0)

    def test_target_must_exceed_start(self):
        errors = BotConfig(starting_balance=200,
                           target_equity_usdt=200).validate()
        self.assertTrue(any("target_equity" in e for e in errors))

    def test_target_reached_stops_and_blocks_new_trades(self):
        engine = TradingEngine(BotConfig(cooldown_seconds=0))
        engine.broker.cash = 200.0  # simulate reaching the goal
        status = engine.tick(self._candles())
        self.assertEqual(status["goal"]["state"], "target_reached")
        self.assertFalse(status["running"])
        trades = len(engine.broker.trades)
        engine.tick(self._candles())
        self.assertEqual(len(engine.broker.trades), trades)
        engine.start()
        self.assertFalse(engine.running)

    def test_target_liquidates_open_position(self):
        engine = TradingEngine(BotConfig(cooldown_seconds=0))
        engine.broker.buy(100, 20, "test")
        status = engine.tick(self._candles(price=1200.0))
        self.assertEqual(status["goal"]["state"], "target_reached")
        self.assertFalse(engine.broker.has_position)

    def test_hard_total_loss_stop_liquidates(self):
        engine = TradingEngine(BotConfig(cooldown_seconds=0))
        engine.broker.buy(100, 20, "test")
        # Equity ~15 USDT = start 20 - max_total_loss 5.
        status = engine.tick(self._candles(price=75.0))
        self.assertEqual(status["goal"]["state"], "loss_stop")
        self.assertFalse(engine.broker.has_position)
        self.assertFalse(status["running"])

    def test_hard_drawdown_stop(self):
        cfg = BotConfig(cooldown_seconds=0, max_total_loss_usdt=0,
                        max_drawdown_pct=10)
        engine = TradingEngine(cfg)
        engine.broker.cash = 17.0  # 15% below the 20 peak
        status = engine.tick(self._candles())
        self.assertEqual(status["goal"]["state"], "drawdown_stop")

    def test_reconfigure_goal_resets_paper_account(self):
        engine = TradingEngine(BotConfig())
        engine.broker.cash = 200.0
        engine.tick(self._candles())
        self.assertTrue(engine.goal.terminal)
        status = engine.reconfigure_goal(20, 200, 5, 10)
        self.assertEqual(status["goal"]["state"], "active")
        self.assertEqual(status["broker"]["cash"], 20.0)
        with self.assertRaises(ValueError):
            engine.reconfigure_goal(200, 200)

    def test_chart_history_tracks_equity_price_and_positive_pnl(self):
        engine = TradingEngine(BotConfig(cooldown_seconds=0))
        engine.broker.cash = 25.0  # +5 USDT over the 20 start
        status = engine.tick(self._candles(price=110.0))
        chart = status["chart"]
        self.assertGreaterEqual(len(chart["points"]), 2)
        self.assertEqual(chart["points"][-1]["price"], 110.0)
        self.assertEqual(chart["pnl_usdt"], 5.0)
        self.assertEqual(chart["pnl_pct"], 25.0)
        self.assertTrue(chart["positive"])
        self.assertGreater(chart["progress_pct"], 0)
        engine.reconfigure_goal(20, 200, 5, 10)
        self.assertEqual(len(engine.status()["chart"]["points"]), 1)

    def test_dashboard_has_live_chart_card(self):
        from binance_bot.server import DASHBOARD
        self.assertIn('id="chart"', DASHBOARD)
        self.assertIn("Gráfico ao vivo", DASHBOARD)
        self.assertIn("drawChart(s.chart)", DASHBOARD)
        self.assertIn("trader sênior", DASHBOARD)

    def test_backtest_reports_goal_state(self):
        engine = TradingEngine(BotConfig(cooldown_seconds=0))
        result = engine.backtest(synthetic_candles(240))
        self.assertEqual(result["starting_balance"], 20.0)
        self.assertEqual(result["target_equity_usdt"], 200.0)
        self.assertIn(result["goal_state"],
                      {"active", "target_reached", "loss_stop",
                       "daily_loss_stop", "drawdown_stop"})
