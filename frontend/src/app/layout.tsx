import type { Metadata, Viewport } from "next";
import "./globals.css";
import { AuthProvider } from "@/lib/auth";
import { LocaleRoot } from "@/components/LocaleRoot";
import { THEME_BOOT } from "@/lib/theme";
import { LANG_BOOT } from "@/lib/lang-boot";

export const metadata: Metadata = {
  title: { default: "EUNOIA · Elevate Project", template: "%s · EUNOIA" },
  description: "A calm companion for everyday wellbeing.",
};
export const viewport: Viewport = { themeColor: "#F1EEE4", width: "device-width", initialScale: 1, viewportFit: "cover" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" dir="ltr" data-theme="light" suppressHydrationWarning>
      <head><script dangerouslySetInnerHTML={{ __html: THEME_BOOT + LANG_BOOT }} /></head>
      <body>
        <AuthProvider><LocaleRoot>{children}</LocaleRoot></AuthProvider>
      </body>
    </html>
  );
}
