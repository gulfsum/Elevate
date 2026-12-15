import type { CapacitorConfig } from "@capacitor/cli";

// iPhone and Android apps wrap the static export of this Next.js app (npm run build:static -> out/).
// See mobile/README.md for the widget, reminders and the steps that need a Mac or Android Studio.
const config: CapacitorConfig = {
  appId: "com.elevateproject.eunoia",   // placeholder: replace with the registered bundle id before the first build
  appName: "EUNOIA",
  webDir: "out",
  plugins: {
    LocalNotifications: { smallIcon: "ic_stat_eunoia", iconColor: "#46675E" },
  },
};

export default config;
