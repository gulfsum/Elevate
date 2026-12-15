# EUNOIA on iPhone and Android: reminders and the Home Screen widget

The phone apps wrap the static export of this Next.js app with Capacitor 9 (`capacitor.config.ts`, `webDir: "out"`).
This folder holds the native pieces that cannot live in the web app. **None of it has been compiled yet**: it needs a Mac
with Xcode (iOS) and Android Studio (Android). The web side (`src/lib/reminders.ts`, `src/lib/widget.ts`) is done and tested.

## First-time setup
```bash
npm run build:static            # NEXT_OUTPUT=export next build -> out/
npx cap add ios && npx cap add android
npx cap sync
```

## Gentle reminders (both platforms)
Uses `@capacitor/local-notifications`. Everything is scheduled on the device, nothing is pushed from a server.
- `src/lib/reminders.ts` plans the next 14 days (evening check-in, optional morning thought, optional quiet weekends)
  and re-plans every time the app opens, so the copy rotates and the window never runs out.
- Tapping a check-in opens Home with the mood row already open (`/dashboard?checkin=1`).
- Android: add a monochrome `ic_stat_eunoia` drawable in `android/app/src/main/res/drawable/`.
- iOS asks permission the first time the person turns a reminder on, never at launch.

## Home Screen widget: "A thought for today"
The app hands the widget **only** the day's thought, its source, the date and the language. Never mood, journal or programme data.

### iOS (WidgetKit)
1. In Xcode, File → New → Target → Widget Extension, name it `EunoiaWidget`, untick "Include Configuration App Intent".
2. Replace its Swift file with `ios/EunoiaWidget/EunoiaThoughtWidget.swift`.
3. Add `ios/App/EunoiaWidgetPlugin.swift` to the App target and register it in `AppDelegate`/the bridge view controller
   (`bridge?.registerPluginInstance(EunoiaWidgetPlugin())`).
4. Signing & Capabilities → App Groups → `group.com.elevateproject.eunoia` on **both** targets.
5. Optional: URL scheme `eunoia` so tapping the widget opens Home.

### Android (AppWidget)
1. Copy `android/java/*.kt` into `android/app/src/main/java/com/elevateproject/eunoia/` (fix the package if different).
2. Copy `android/res/layout/widget_thought.xml` and `android/res/xml/thought_widget_info.xml` into `res/`.
   Add a rounded `drawable/widget_background.xml` (#263D34, 24dp corners) and `string/widget_description`.
3. Register in `AndroidManifest.xml`:
   ```xml
   <receiver android:name=".ThoughtWidgetProvider" android:exported="false">
     <intent-filter><action android:name="android.appwidget.action.APPWIDGET_UPDATE" /></intent-filter>
     <meta-data android:name="android.appwidget.provider" android:resource="@xml/thought_widget_info" />
   </receiver>
   ```
4. In `MainActivity`, call `registerPlugin(EunoiaWidgetPlugin::class.java)` before `super.onCreate`.

Both widgets switch to right-to-left for Arabic and, if the app has not been opened today, show "Open EUNOIA for today's
thought" rather than yesterday's thought.
