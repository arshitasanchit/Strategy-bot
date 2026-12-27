# Strategy-bot

Local PC Indian options paper-trading bot. The current version is a safe scaffold: paper simulation and tests are implemented, while real orders remain disabled unless explicitly enabled and approved in code.

## Included

- Finite capacity-aware concurrent paper runs with a bounded queue.
- Per-candidate measurements and ranked candidates using P&L after costs per unit capital, drawdown, capital required, and liquidity.
- Long and short paper positions with position-capital, daily-loss, and daily-trade limits.
- Option-chain ATM and max-pain candidate selection with data-quality checks.
- Angel One client with direct `loginByPassword` authentication, logout/error mapping, and explicit real-order approval gates.
- Loopback-only local dashboard with logout status and a **Login & Resync** form.
- Local session storage with file permissions `0600`; tokens are never committed or logged.

## Run tests

```bash
python3 -m unittest discover -s tests -v
```

## Run the paper demo

```bash
python3 -m strategy_bot demo
```

## Start the local dashboard

```bash
python3 -m strategy_bot serve
```

The dashboard binds only to loopback. Configure Angel One through local environment variables or your local secret manager; never paste secret values into the repository or chat:

```bash
export ANGEL_ONE_API_KEY="your-api-key"
export ANGEL_ONE_CLIENT_CODE="your-client-id"
```

Open the dashboard and enter your Angel One PIN and current TOTP in **Login & Resync**. PIN and TOTP are sent only to Angel One and are not stored. The direct login flow does not use a browser redirect URL.

Angel One may require client IP/MAC headers. The client detects them automatically; if needed, set `ANGEL_ONE_CLIENT_LOCAL_IP`, `ANGEL_ONE_CLIENT_PUBLIC_IP`, and `ANGEL_ONE_CLIENT_MAC_ADDRESS` locally.

Real orders require a registered static public IPv4, daily Angel One login, `STRATEGY_BOT_LIVE_ORDERS=1`, and explicit approval in code. Angel One sessions can expire at midnight, so use **Login & Resync** after logout.

Paper fills are simulated and do not guarantee profits. Naked short-option strategies can have unlimited loss.

## Android app

A separate standalone native Android app lives in `android/`. It uses the same direct Angel One login flow with API key, Client ID, PIN, and TOTP fields, plus synthetic paper demo and live LTP paper quotes. See [android/README.md](android/README.md) for build instructions.
