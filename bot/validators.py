"""
validators.py — Input validation for CLI arguments before any API call is made.
"""

from decimal import Decimal, InvalidOperation

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET"}  # STOP_MARKET = bonus type


def validate_symbol(symbol: str) -> str:
    """Uppercase, non-empty symbol like BTCUSDT."""
    symbol = symbol.strip().upper()
    if not symbol:
        raise ValueError("Symbol cannot be empty.")
    if not symbol.isalnum():
        raise ValueError(f"Symbol must be alphanumeric (e.g. BTCUSDT), got: '{symbol}'")
    return symbol


def validate_side(side: str) -> str:
    """Must be BUY or SELL (case-insensitive)."""
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValueError(f"Side must be one of {VALID_SIDES}, got: '{side}'")
    return side


def validate_order_type(order_type: str) -> str:
    """Must be MARKET, LIMIT, or STOP_MARKET."""
    order_type = order_type.strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValueError(f"Order type must be one of {VALID_ORDER_TYPES}, got: '{order_type}'")
    return order_type


def validate_quantity(quantity: str) -> str:
    """Must be a positive decimal number."""
    try:
        qty = Decimal(quantity)
    except InvalidOperation:
        raise ValueError(f"Quantity must be a number, got: '{quantity}'")
    if qty <= 0:
        raise ValueError(f"Quantity must be positive, got: {qty}")
    # Return as string to avoid float precision issues
    return str(qty)


def validate_price(price: str | None, order_type: str) -> str | None:
    """Price is required for LIMIT orders and must be positive."""
    if order_type in ("LIMIT", "STOP_MARKET"):
        if price is None:
            raise ValueError(f"Price is required for {order_type} orders.")
        try:
            p = Decimal(price)
        except InvalidOperation:
            raise ValueError(f"Price must be a number, got: '{price}'")
        if p <= 0:
            raise ValueError(f"Price must be positive, got: {p}")
        return str(p)
    if price is not None:
        # Warn but don't error — just ignore for MARKET
        return None
    return None


def validate_all(symbol: str, side: str, order_type: str, quantity: str, price: str | None) -> dict:
    """
    Run all validations in one call.
    Returns a cleaned dict ready to pass to orders.build_order_params().
    """
    return {
        "symbol": validate_symbol(symbol),
        "side": validate_side(side),
        "order_type": validate_order_type(order_type),
        "quantity": validate_quantity(quantity),
        "price": validate_price(price, order_type.strip().upper()),
    }
