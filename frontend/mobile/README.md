# EUNOIA on iPhone and Android: build, reminders and the Home Screen widget

The phone apps wrap the static export of this Next.js app with Capacitor 9 (`capacitor.config.ts`, `webDir: "out"`).
The native projects live in `frontend/ios` and `frontend/android` and are committed. CI (`.github/workflows/mobile.yml`)
builds both on every push: a debug APK for Android, and an unsigned simulator build for iOS.
Signing and uploading to the stores needs Aser's Apple and Google accounts: see `docs/LAUNCH.md`.

## Build
Capacitor 9 needs Node 24 or newer.
```bash
npm ci
NEXT_PUBLIC_API_URL=https://api.<your-domain> npm run build:static   # NEXT_OUTPUT=export next build -> out/
npx cap sync
npx cap open ios        # Xcode: pick your team, then Product > Archive
npx cap open android    # Android Studio: Build > Generate Signed App Bundle
```
Store purchases need `NEXT_PUBLIC_REVENUECAT_IOS_KEY` and `NEXT_PUBLIC_REVENUECAT_ANDROID_KEY` at build time.
While the beta keeps Premium free, they can be left empty.

## Gentle reminders (both platforms)
Uses `@capacitor/local-notifications`. Everything is scheduled on the device, nothing is pushed from a server.
- `src/lib/reminders.ts` plans the next 14 days (evening check-in, optional morning thought, optional quiet weekends)
  and re-plans every time the app opens, so the copy rotates and the window never runs out.
- Tapping a check-in opens Home with the mood row already open (`/dashboard?checkin=1`).
- Android: the monochrome `ic_stat_eunoia` drawable is in `android/app/src/main/res/drawable/`.
- iOS asks permission the first time the person turns a reminder on, never at launch.

## Home Screen widget: "A thought for today"
The app hands the widget **only** the day's thought, its source, the date and the language. Never mood, journal or programme data.

Already wired into both native projects:
- **iOS:** the `EunoiaWidget` extension target (added by `mobile/scripts/add_ios_widget.rb`), `EunoiaWidgetPlugin.swift`
  registered by `EunoiaBridgeViewController`, and the App Group `group.com.elevateproject.eunoia` on both targets.
  In Xcode, turn on App Groups for your team once (Signing & Capabilities) so the group is created in your account.
- **Android:** `ThoughtWidgetProvider` and `EunoiaWidgetPlugin` (Java) in `android/app/src/main/java/com/elevateproject/eunoia/`,
  registered in `MainActivity` and `AndroidManifest.xml`, with the layout, background and English/Arabic strings in `res/`.

Both widgets switch to right-to-left for Arabic and, if the app has not been opened today, show "Open EUNOIA for today's
thought" rather than yesterday's thought.
