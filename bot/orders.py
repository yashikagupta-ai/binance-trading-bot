"""
orders.py — Order-building and placement logic.
"""

from .client import BinanceClient
from .logging_config import get_logger

logger = get_logger(__name__)


def build_order_params(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: str | None = None,
) -> dict:
    """
    Construct the params dict for a Binance Futures order.
    """
    params: dict = {
        "symbol": symbol,
        "side": side,
        "type": order_type,
        "quantity": quantity,
    }

    if order_type == "LIMIT":
        if not price:
            raise ValueError("Price is required for LIMIT orders.")
        params["price"] = price
        params["timeInForce"] = "GTC"

    elif order_type == "STOP_MARKET":
        if not price:
            raise ValueError("Stop price is required for STOP_MARKET orders.")
        params["stopPrice"] = price
        # No price field for STOP_MARKET

    return params


def place_order(client: BinanceClient, **validated_inputs) -> dict:

    params = build_order_params(
        symbol=validated_inputs["symbol"],
        side=validated_inputs["side"],
        order_type=validated_inputs["order_type"],
        quantity=validated_inputs["quantity"],
        price=validated_inputs.get("price"),
    )

    logger.info(
        "Placing %s %s order | symbol=%s qty=%s price=%s",
        params["side"],
        params["type"],
        params["symbol"],
        params["quantity"],
        params.get("price") or params.get("stopPrice", "MARKET"),
    )

    response = client.place_order(**params)

    logger.info(
        "Order placed successfully | orderId=%s status=%s executedQty=%s avgPrice=%s",
        response.get("orderId"),
        response.get("status"),
        response.get("executedQty"),
        response.get("avgPrice"),
    )

    return response


def format_order_summary(params: dict) -> str:
    """Human-readable summary of what we're about to submit."""
    price_str = params.get("price") or params.get("stopPrice", "MARKET")
    lines = [
        "─" * 45,
        "  ORDER REQUEST SUMMARY",
        "─" * 45,
        f"  Symbol    : {params['symbol']}",
        f"  Side      : {params['side']}",
        f"  Type      : {params['type']}",
        f"  Quantity  : {params['quantity']}",
        f"  Price     : {price_str}",
    ]
    if "timeInForce" in params:
        lines.append(f"  TIF       : {params['timeInForce']}")
    lines.append("─" * 45)
    return "\n".join(lines)


def format_order_response(response: dict) -> str:
    """Human-readable summary of the API response."""
    lines = [
        "─" * 45,
        "  ORDER RESPONSE",
        "─" * 45,
        f"  Order ID    : {response.get('orderId', 'N/A')}",
        f"  Client OID  : {response.get('clientOrderId', 'N/A')}",
        f"  Status      : {response.get('status', 'N/A')}",
        f"  Executed Qty: {response.get('executedQty', '0')}",
        f"  Avg Price   : {response.get('avgPrice', 'N/A')}",
        f"  Symbol      : {response.get('symbol', 'N/A')}",
        f"  Side        : {response.get('side', 'N/A')}",
        f"  Type        : {response.get('type', 'N/A')}",
        "─" * 45,
    ]
    return "\n".join(lines)
