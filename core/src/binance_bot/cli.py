from __future__ import annotations

import argparse
import json
from dataclasses import replace

from .binance_client import BinanceClient
from .config import BotConfig
from .engine import TradingEngine
from .market import fetch_candles, synthetic_candles
from .server import serve


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="binance-bot")
    sub = parser.add_subparsers(dest="command", required=True)
    goal = argparse.ArgumentParser(add_help=False)
    goal.add_argument("--starting-balance", type=float,
                      help="paper start capital USDT (default 20)")
    goal.add_argument("--target-equity", type=float,
                      help="stop at this equity USDT (default 200)")
    goal.add_argument("--max-total-loss", type=float,
                      help="hard total-loss stop USDT (default 5)")
    goal.add_argument("--max-drawdown-pct", type=float,
                      help="hard drawdown stop %% (default 10)")
    serve_parser = sub.add_parser("serve", parents=[goal],
                                  help="dashboard + paper engine")
    serve_parser.add_argument("--host", default="127.0.0.1")
    serve_parser.add_argument("--port", type=int, default=8765)
    desktop_parser = sub.add_parser(
        "desktop", parents=[goal],
        help="tela desktop (abre o navegador) + paper engine")
    desktop_parser.add_argument("--host", default="127.0.0.1")
    desktop_parser.add_argument("--port", type=int, default=8765)
    sub.add_parser("tick", parents=[goal],
                   help="one paper tick (public data or synthetic fallback)")
    sub.add_parser("backtest", parents=[goal], help="offline synthetic backtest")
    sub.add_parser("status", parents=[goal],
                   help="print safe config/status (no secrets)")
    sub.add_parser(
        "check-connection",
        help="read-only API-key check (requires env keys; never asks password)",
    )
    args = parser.parse_args(argv)

    config = BotConfig.from_env()
    overrides = {}
    for attr, field in (("starting_balance", "starting_balance"),
                        ("target_equity", "target_equity_usdt"),
                        ("max_total_loss", "max_total_loss_usdt"),
                        ("max_drawdown_pct", "max_drawdown_pct")):
        value = getattr(args, attr, None)
        if value is not None:
            overrides[field] = value
    if overrides:
        config = replace(config, **overrides)
    errors = config.validate()
    if errors:
        print(json.dumps({"errors": errors}, indent=2))
        return 2

    if args.command == "status":
        print(json.dumps(config.public_status(), indent=2))
        return 0
    if args.command == "check-connection":
        if not (config.api_key and config.api_secret):
            print("No API key configured. Paper mode works without keys.")
            print("Set BINANCE_API_KEY/BINANCE_API_SECRET in the environment")
            print("only after creating a Spot key with withdrawals DISABLED.")
            return 0
        client = BinanceClient(config)
        account = client.account()
        restrictions = client.api_restrictions()
        print(json.dumps({
            "connected": True,
            "testnet": config.use_testnet,
            "can_trade": account.get("canTrade") if isinstance(account, dict) else None,
            "withdrawals_enabled": (
                restrictions.get("enableWithdrawals")
                if isinstance(restrictions, dict) else None
            ),
        }, indent=2))
        return 0

    engine = TradingEngine(config)
    if args.command == "serve":
        serve(engine, host=args.host, port=args.port)
        return 0
    if args.command == "desktop":
        serve(engine, host=args.host, port=args.port, open_browser=True)
        return 0
    if args.command == "tick":
        candles, source = fetch_candles(config)
        engine.data_source = source
        print(json.dumps(engine.tick(candles), indent=2, default=str))
        return 0
    if args.command == "backtest":
        print(json.dumps(engine.backtest(synthetic_candles(240)), indent=2))
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
