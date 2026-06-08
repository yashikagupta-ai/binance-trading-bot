# Binance Futures Testnet Trading Bot

A clean, production-structured Python CLI application for placing orders on the **Binance Futures Testnet (USDT-M)**. Built with raw REST calls (no third-party Binance SDK), structured logging, and full input validation.

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST client (HMAC auth, request signing)
│   ├── orders.py          # Order building, placement, and formatting
│   ├── validators.py      # Input validation (symbol, side, type, qty, price)
│   └── logging_config.py  # Rotating file + console logging setup
├── cli.py                 # CLI entry point (argparse)
├── logs/
│   └── trading_bot.log    # Auto-created on first run
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Get Testnet Credentials

1. Go to [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in (GitHub OAuth supported)
3. Navigate to **API Key** section and generate a key pair
4. Copy your **API Key** and **Secret Key**

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

> Only `requests` is required. Python 3.10+ recommended (uses `str | None` type hints).

### 3. Set Credentials (Optional but Recommended)

**Windows (PowerShell):**
```powershell
$env:BINANCE_TESTNET_API_KEY = "your_api_key_here"
$env:BINANCE_TESTNET_API_SECRET = "your_api_secret_here"
```

**Linux / macOS:**
```bash
export BINANCE_TESTNET_API_KEY="your_api_key_here"
export BINANCE_TESTNET_API_SECRET="your_api_secret_here"
```

If not set, the CLI will prompt you for them at runtime.

---

## How to Run

### Place a MARKET order (BUY)

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

### Place a LIMIT order (SELL)

```bash
python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.01 --price 3800
```

### Place a STOP_MARKET order (Bonus — stop-loss style)

```bash
python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --price 68000
```

### View account balances

```bash
python cli.py --account
```

### Verbose mode (show DEBUG logs in terminal)

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001 --verbose
```

### Full argument reference

```
--symbol    / -s   Trading pair (e.g. BTCUSDT, ETHUSDT)
--side             BUY or SELL
--type      / -t   MARKET | LIMIT | STOP_MARKET
--quantity  / -q   Order quantity (e.g. 0.001)
--price     / -p   Required for LIMIT and STOP_MARKET orders
--account          Show account balances (no order placed)
--verbose   / -v   Enable DEBUG-level console output
```

---

## Example Output

```
─────────────────────────────────────────────
  ORDER REQUEST SUMMARY
─────────────────────────────────────────────
  Symbol    : BTCUSDT
  Side      : BUY
  Type      : MARKET
  Quantity  : 0.001
  Price     : MARKET
─────────────────────────────────────────────
Submit this order? [y/N]: y
─────────────────────────────────────────────
  ORDER RESPONSE
─────────────────────────────────────────────
  Order ID    : 4751829301
  Client OID  : x-HNASMEFbfe8e7a9c2d4
  Status      : FILLED
  Executed Qty: 0.001
  Avg Price   : 69842.30
  Symbol      : BTCUSDT
  Side        : BUY
  Type        : MARKET
─────────────────────────────────────────────
✓ Order submitted successfully! Log written to: logs/trading_bot.log
```

---

## Logging

All activity is logged to `logs/trading_bot.log`:

- **DEBUG**: Full API request/response bodies
- **INFO**: Order placement summaries (orderId, status, executedQty, avgPrice)
- **WARNING**: Validation failures, ignored input
- **ERROR**: API errors, network failures

The log file rotates at **5 MB**, keeping 3 backups. The console only shows WARNING+ to keep terminal output clean.

Sample log lines:
```
2026-06-08 16:02:15 | INFO     | bot.orders | Placing BUY MARKET order | symbol=BTCUSDT qty=0.001 price=MARKET
2026-06-08 16:02:15 | INFO     | bot.orders | Order placed successfully | orderId=4751829301 status=FILLED executedQty=0.001 avgPrice=69842.30
2026-06-08 16:14:37 | INFO     | bot.orders | Placing SELL LIMIT order | symbol=ETHUSDT qty=0.01 price=3800.00
2026-06-08 16:14:37 | INFO     | bot.orders | Order placed successfully | orderId=4751834892 status=NEW executedQty=0 avgPrice=0
```

---

## Error Handling

| Scenario | Behaviour |
|---|---|
| Missing required args | `argparse` prints usage and exits |
| Invalid side / type | Validator raises descriptive `ValueError` before any API call |
| Non-numeric quantity / price | Validator catches `InvalidOperation` |
| API error (e.g. invalid symbol) | `BinanceAPIError` prints code + message, logs, exits 1 |
| Network failure / timeout | `ConnectionError` / `TimeoutError` caught, logged, exits 1 |
| Non-JSON API response | Caught and logged with raw body |

---

## Bonus Feature: STOP_MARKET Orders

In addition to MARKET and LIMIT, the bot supports **STOP_MARKET** orders — a stop-loss order type that triggers a market order when price crosses the stop level:

```bash
python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --price 68000
```

---

## Assumptions

- Tested against **USDT-M Futures Testnet** (`https://testnet.binancefuture.com`)
- Uses `reduceOnly=false` by default (opening positions, not closing)
- `timeInForce` defaults to `GTC` for LIMIT orders
- Python **3.10+** required (union type hint `str | None` syntax)
- No third-party Binance library used — all REST calls made directly with `requests`
