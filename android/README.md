# Strategy-bot Android

Standalone native Android app in `android/`. The PC version in the repository root is unchanged.

## Included

- Finite paper runner with bounded concurrency and queue.
- Long and short paper positions with position-capital, daily-loss, and daily-trade limits.
- Ranked candidates using P&L after costs per unit capital, drawdown, capital required, and liquidity.
- **Login & Resync** through Angel One publisher login and the `strategybot://auth` deep link.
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

Configure the SmartAPI app redirect URL as `strategybot://auth`. The API key and session tokens are stored using `EncryptedSharedPreferences` with Android Keystore-backed encryption. Real orders require a registered static public IPv4 and explicit approval.
