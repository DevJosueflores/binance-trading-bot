from __future__ import annotations

import hashlib
import hmac
import json
import time
import urllib.parse
import urllib.request

from .config import BotConfig
from .strategy import Candle


class LiveTradingDisabled(RuntimeError):
    pass


def sign_query(secret: str, query: str) -> str:
    return hmac.new(
        secret.encode("utf-8"), query.encode("utf-8"), hashlib.sha256
    ).hexdigest()


class BinanceClient:
    """Binance Spot REST client.

    Public market data needs no key. Signed calls use an API key + secret
    from environment variables only — never a Binance account password.
    Order placement is hard-gated (see place_market_order).
    """

    def __init__(self, config: BotConfig, timeout: float = 10.0):
        self.config = config
        self.timeout = timeout

    def _get_json(self, url: str, headers: dict | None = None) -> object:
        request = urllib.request.Request(url, headers=headers or {})
        with urllib.request.urlopen(request, timeout=self.timeout) as response:
            return json.loads(response.read().decode("utf-8"))

    def klines(self, symbol: str, interval: str, limit: int = 100) -> list[Candle]:
        query = urllib.parse.urlencode(
            {"symbol": symbol, "interval": interval, "limit": limit}
        )
        raw = self._get_json(f"{self.config.base_url}/api/v3/klines?{query}")
        candles: list[Candle] = []
        for row in raw:  # type: ignore[union-attr]
            candles.append(
                Candle(
                    open_time=int(row[0]),
                    open=float(row[1]),
                    high=float(row[2]),
                    low=float(row[3]),
                    close=float(row[4]),
                    volume=float(row[5]),
                )
            )
        return candles

    def _signed_get(self, path: str, params: dict | None = None) -> object:
        if not (self.config.api_key and self.config.api_secret):
            raise RuntimeError("BINANCE_API_KEY/BINANCE_API_SECRET not configured")
        payload = dict(params or {})
        payload["timestamp"] = int(time.time() * 1000)
        payload["recvWindow"] = 5000
        query = urllib.parse.urlencode(payload)
        signature = sign_query(self.config.api_secret, query)
        url = f"{self.config.base_url}{path}?{query}&signature={signature}"
        return self._get_json(url, headers={"X-MBX-APIKEY": self.config.api_key})

    def account(self) -> object:
        """Read-only account check (balances/permissions)."""
        return self._signed_get("/api/v3/account")

    def api_restrictions(self) -> object:
        """Check key restrictions; live trading refuses withdrawal-enabled keys."""
        return self._signed_get("/sapi/v1/account/apiRestrictions")

    def assert_key_safe_for_live(self) -> None:
        restrictions = self.api_restrictions()
        if isinstance(restrictions, dict) and restrictions.get("enableWithdrawals"):
            raise LiveTradingDisabled(
                "API key has withdrawals enabled — disable withdrawals on the "
                "key before any live trading"
            )

    def place_market_order(self, side: str, quote_amount: float) -> object:
        """Place a Spot market order — disabled unless every gate is open.

        Gates: mode=live, BINANCE_BOT_ALLOW_LIVE=true, non-testnet endpoint,
        keys present, withdrawals disabled on the key. Paper/testnet modes
        never reach the order endpoint through this method.
        """
        cfg = self.config
        if cfg.mode != "live" or not cfg.allow_live or cfg.use_testnet:
            raise LiveTradingDisabled(
                "live orders are disabled (paper/testnet default). "
                "Enable explicitly only after testnet validation and risk limits."
            )
        errors = cfg.validate()
        if errors:
            raise LiveTradingDisabled("; ".join(errors))
        self.assert_key_safe_for_live()
        params = {
            "symbol": cfg.symbol,
            "side": side.upper(),
            "type": "MARKET",
            "quoteOrderQty": f"{quote_amount:.2f}",
            "timestamp": int(time.time() * 1000),
            "recvWindow": 5000,
        }
        query = urllib.parse.urlencode(params)
        signature = sign_query(cfg.api_secret, query)
        body = f"{query}&signature={signature}".encode("utf-8")
        request = urllib.request.Request(
            f"{cfg.base_url}/api/v3/order",
            data=body,
            method="POST",
            headers={
                "X-MBX-APIKEY": cfg.api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            },
        )
        with urllib.request.urlopen(request, timeout=self.timeout) as response:
            return json.loads(response.read().decode("utf-8"))
