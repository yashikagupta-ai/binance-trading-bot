#!/usr/bin/env python3
"""
cli.py — Command-line interface for the Binance Futures Testnet trading bot.

Usage examples:
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
    python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.01 --price 3200
    python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --price 58000
    python cli.py --account   (show account balances)
"""

import argparse
import os
import sys

from bot.client import BinanceClient, BinanceAPIError
from bot.logging_config import setup_logging, get_logger, LOG_FILE
from bot.orders import build_order_params, place_order, format_order_summary, format_order_response
from bot.validators import validate_all

# ------------------------------------------------------------------
# Bootstrap logging before anything else
# ------------------------------------------------------------------
setup_logging()
logger = get_logger("cli")


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------

def get_credentials() -> tuple[str, str]:
    """
    Load API key + secret from environment variables.
    Falls back to prompting the user if not set.
    """
    api_key = os.environ.get("BINANCE_TESTNET_API_KEY", "").strip()
    api_secret = os.environ.get("BINANCE_TESTNET_API_SECRET", "").strip()

    if not api_key:
        api_key = input("Enter your Binance Testnet API Key: ").strip()
    if not api_secret:
        api_secret = input("Enter your Binance Testnet API Secret: ").strip()

    if not api_key or not api_secret:
        print("✗ API key and secret are required.")
        sys.exit(1)

    return api_key, api_secret


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Place orders on Binance Futures Testnet (USDT-M)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  Market buy:
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

  Limit sell:
    python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.01 --price 3200

  Stop-market sell (bonus):
    python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --price 58000

  Show account balances:
    python cli.py --account

Environment variables (optional — avoids typing credentials each run):
  BINANCE_TESTNET_API_KEY
  BINANCE_TESTNET_API_SECRET
        """,
    )

    # Order arguments
    order_group = parser.add_argument_group("Order parameters")
    order_group.add_argument("--symbol", "-s", type=str, help="Trading pair, e.g. BTCUSDT")
    order_group.add_argument("--side", type=str, choices=["BUY", "SELL", "buy", "sell"], help="BUY or SELL")
    order_group.add_argument(
        "--type", "-t", dest="order_type",
        type=str, choices=["MARKET", "LIMIT", "STOP_MARKET", "market", "limit", "stop_market"],
        help="Order type: MARKET | LIMIT | STOP_MARKET",
    )
    order_group.add_argument("--quantity", "-q", type=str, help="Order quantity (e.g. 0.001)")
    order_group.add_argument("--price", "-p", type=str, default=None, help="Limit/stop price (required for LIMIT and STOP_MARKET)")

    # Utility arguments
    parser.add_argument("--account", action="store_true", help="Show account balances instead of placing an order")
    parser.add_argument("--verbose", "-v", action="store_true", help="Print DEBUG logs to console as well")

    return parser


def print_account(client: BinanceClient):
    """Fetch and print non-zero asset balances."""
    print("\nFetching account info…")
    account = client.get_account()
    assets = [a for a in account.get("assets", []) if float(a.get("walletBalance", 0)) > 0]

    if not assets:
        print("  No assets with non-zero balance found.")
        return

    print(f"\n{'Asset':<10} {'Wallet Balance':>18} {'Unrealized PnL':>18}")
    print("─" * 50)
    for a in assets:
        print(
            f"{a['asset']:<10} {float(a['walletBalance']):>18.6f} {float(a.get('unrealizedProfit', 0)):>18.6f}"
        )
    print()


# ------------------------------------------------------------------
# Main
# ------------------------------------------------------------------

def main():
    parser = build_parser()
    args = parser.parse_args()

    # Enable verbose console logging if requested
    if args.verbose:
        import logging
        logging.getLogger().handlers[1].setLevel(logging.DEBUG)  # console handler

    api_key, api_secret = get_credentials()
    client = BinanceClient(api_key=api_key, api_secret=api_secret)

    # ── Account mode ───────────────────────────────────────────────
    if args.account:
        try:
            print_account(client)
        except BinanceAPIError as exc:
            print(f"\n✗ API Error {exc.code}: {exc.message}")
            logger.error("Account fetch failed: %s", exc)
            sys.exit(1)
        except ConnectionError as exc:
            print(f"\n✗ Network error: {exc}")
            logger.error("Network error: %s", exc)
            sys.exit(1)
        return

    # ── Order mode — require all order args ───────────────────────
    missing = [
        name for name, val in [
            ("--symbol", args.symbol),
            ("--side", args.side),
            ("--type", args.order_type),
            ("--quantity", args.quantity),
        ] if not val
    ]
    if missing:
        parser.error(f"The following arguments are required for placing an order: {', '.join(missing)}")

    # Validate inputs
    try:
        validated = validate_all(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
        )
    except ValueError as exc:
        print(f"\n✗ Validation error: {exc}")
        logger.warning("Validation failed: %s", exc)
        sys.exit(1)

    # Show request summary
    preview_params = build_order_params(
        symbol=validated["symbol"],
        side=validated["side"],
        order_type=validated["order_type"],
        quantity=validated["quantity"],
        price=validated.get("price"),
    )
    print(format_order_summary(preview_params))

    # Confirm before sending (skip in non-interactive / piped environments)
    if sys.stdin.isatty():
        confirm = input("Submit this order? [y/N]: ").strip().lower()
        if confirm != "y":
            print("Order cancelled.")
            logger.info("Order cancelled by user.")
            sys.exit(0)

    # Place the order
    try:
        response = place_order(client, **validated)
    except BinanceAPIError as exc:
        print(f"\n✗ Order failed — API Error {exc.code}: {exc.message}")
        logger.error("Order placement failed: %s", exc)
        sys.exit(1)
    except (ConnectionError, TimeoutError) as exc:
        print(f"\n✗ Order failed — Network error: {exc}")
        logger.error("Network error during order placement: %s", exc)
        sys.exit(1)
    except Exception as exc:
        print(f"\n✗ Unexpected error: {exc}")
        logger.exception("Unexpected error during order placement")
        sys.exit(1)

    # Print response
    print(format_order_response(response))
    print(f"✓ Order submitted successfully! Log written to: {LOG_FILE}\n")


if __name__ == "__main__":
    main()
