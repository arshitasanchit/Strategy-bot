# Strategy-bot Android

Standalone native Android app in `android/`.

## Included

- Finite paper runner with bounded concurrency and queue.
- Long and short paper positions with position-capital, daily-loss, and daily-trade limits.
- Ranked candidates using P&L after costs per unit capital, drawdown, capital required, and liquidity.
- **Login & Resync** through Angel One direct `loginByPassword` authentication.
- **Run live paper** fetches live LTP entry/exit quotes from Angel One for the entered exchange, trading symbol, and symbol token. The default is Nifty 50 (`NSE`, token `99926000`). It shows 1-unit paper P&L with `live` data quality.
- The synthetic **Run paper demo** remains available separately.
- Real orders remain disabled; there is no order-placement UI.

## Build

Prerequisites: JDK 17, Android SDK 34, and Gradle 8.7+ or Android Studio.

Open `android/` in Android Studio, or run from `android/`:

```bash
gradle :app:assembleDebug
gradle :app:testDebugUnitTest
gradle :app:connectedDebugAndroidTest
```

The project does not include a Gradle wrapper binary; use your installed Gradle or Android Studio. Instrumentation tests require an emulator or Android device; CI also runs them on an emulator.

## Angel One setup

Create or verify a SmartAPI app with a Trading API key and register your static public IPv4. In the app, enter the **API key**, **Client ID**, your Angel One **PIN**, and a current **TOTP** code, then tap **Login & Resync**.

PIN and TOTP are sent only to Angel One and are not stored. API key, Client ID, and session tokens are stored using `EncryptedSharedPreferences` with Android Keystore-backed encryption. The app detects client IP/MAC headers automatically; real orders require a registered static public IPv4 and explicit approval.

For **Run live paper**, log in first, then enter the exchange, trading symbol, and symbol token. Instrument tokens come from Angel One's scrip master. Live paper uses two LTP quotes and does not place orders.
