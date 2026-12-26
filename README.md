# Strategy-bot

Local Indian options paper-trading bot scaffold. This initial version simulates paper positions only; it does not include live orders or broker credentials.

## Run tests

```bash
python3 -m unittest discover -s tests -v
```

The bot is intended to run on a local PC. API keys, PINs, TOTP secrets, and access tokens must never be committed to this repository.
