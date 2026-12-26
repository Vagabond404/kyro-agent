# KYRO Android (Flutter)

Native English Android app with **matte Light & Dark themes** (Linear/Stripe aesthetic, zero neon AI-slop), upright **Losange** mascot (no mouth, no spin, customizable accent color), **real-time PC approval cards**, **dynamic notifications**, and **4 home-screen widgets** (`2×2`, `4×2` actions, `4×2` status, `4×1` slim bar).

## What's Included
- `lib/theme.dart` — Light & Dark matte design tokens
- `lib/widgets/losange_mascot.dart` — CustomPainter upright diamond mascot
- `lib/services/kyro_api.dart` — Bearer-authenticated client + approval queue + `home_widget` sync
- `lib/screens/assistant_screen.dart` — Voice/text assistant + inline approval card
- `lib/screens/activity_screen.dart` — CPU/RAM/Bot stats, pending approvals, background tasks
- `lib/screens/settings_screen.dart` — Server pairing, Dark/Light/System toggle, mascot color swatches, paired PCs
- `android_widgets/res/layout/` — 4 home-screen widget XML layouts (`compact`, `actions`, `status`, `bar`)
- `android_widgets/res/values/` & `values-night/` — Light/Dark theme colors (copy into `android/app/src/main/res/` after `flutter create`)

## Build the APK on Windows

JDK 17 is already installed. Once **Flutter SDK** and **Android SDK** are installed:

```powershell
cd kyro_flutter
flutter create --platforms=android .
Copy-Item -Recurse -Force android_widgets\res\* android\app\src\main\res\
flutter pub get
flutter build apk --release
```

Output APK: `build/app/outputs/flutter-apk/app-release.apk`
