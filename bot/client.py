"""
client.py — Binance Futures Testnet API client (raw REST, no third-party SDK).
Handles authentication (HMAC-SHA256), request signing, and HTTP execution.
"""

import hashlib
import hmac
import logging
import time
from urllib.parse import urlencode

import requests

from .logging_config import get_logger

logger = get_logger(__name__)

TESTNET_BASE_URL = "https://testnet.binancefuture.com"


class BinanceClient:
    """Thin wrapper around the Binance Futures REST API (USDT-M testnet)."""

    def __init__(self, api_key: str, api_secret: str, base_url: str = TESTNET_BASE_URL):
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update({"X-MBX-APIKEY": self.api_key})

    # Internal helpers

    def _sign(self, params: dict) -> dict:
        """Append timestamp + HMAC-SHA256 signature to a params dict."""
        params["timestamp"] = int(time.time() * 1000)
        query_string = urlencode(params)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    def _request(self, method: str, endpoint: str, signed: bool = False, **kwargs) -> dict:
        """Execute an HTTP request and return the parsed JSON response."""
        url = f"{self.base_url}{endpoint}"

        # Merge any caller-supplied params
        params = kwargs.pop("params", {})
        data = kwargs.pop("data", {})

        if signed:
            payload = {**params, **data}
            payload = self._sign(payload)
            if method.upper() in ("GET", "DELETE"):
                params = payload
            else:
                data = payload

        logger.debug("→ %s %s | params=%s | data=%s", method.upper(), url, params, data)

        try:
            response = self.session.request(
                method,
                url,
                params=params or None,
                data=data or None,
                timeout=10,
                **kwargs,
            )
        except requests.exceptions.ConnectionError as exc:
            logger.error("Network error connecting to %s: %s", url, exc)
            raise ConnectionError(f"Cannot reach Binance Testnet ({url}): {exc}") from exc
        except requests.exceptions.Timeout:
            logger.error("Request timed out: %s %s", method, url)
            raise TimeoutError(f"Request timed out: {method} {url}")

        logger.debug("← %s %s", response.status_code, response.text[:500])

        try:
            result = response.json()
        except ValueError:
            logger.error("Non-JSON response (%s): %s", response.status_code, response.text)
            raise ValueError(f"Unexpected non-JSON response: {response.text}")

        if not response.ok:
            code = result.get("code", response.status_code)
            msg = result.get("msg", response.text)
            logger.error("API error %s: %s", code, msg)
            raise BinanceAPIError(code=code, message=msg)

        return result

    # Public API methods

    def get_exchange_info(self) -> dict:
        """Fetch exchange metadata (symbol list, filters, etc.)."""
        return self._request("GET", "/fapi/v1/exchangeInfo")

    def get_account(self) -> dict:
        """Fetch account balances and positions."""
        return self._request("GET", "/fapi/v2/account", signed=True)

    def place_order(self, **order_params) -> dict:
        """
        Place a new order.

        Required keys (at minimum):
            symbol, side, type, quantity
        Additional keys for LIMIT:
            price, timeInForce
        """
        return self._request("POST", "/fapi/v1/order", signed=True, data=order_params)

    def get_order(self, symbol: str, order_id: int) -> dict:
        """Query the status of an existing order."""
        return self._request(
            "GET", "/fapi/v1/order", signed=True, params={"symbol": symbol, "orderId": order_id}
        )

    def cancel_order(self, symbol: str, order_id: int) -> dict:
        """Cancel an open order."""
        return self._request(
            "DELETE",
            "/fapi/v1/order",
            signed=True,
            data={"symbol": symbol, "orderId": order_id},
        )


class BinanceAPIError(Exception):
    """Raised when the Binance API returns an error response."""

    def __init__(self, code: int | str, message: str):
        self.code = code
        self.message = message
        super().__init__(f"[{code}] {message}")
