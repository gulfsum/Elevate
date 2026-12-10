import type { Metadata, Viewport } from "next";
import "./globals.css";
import { AuthProvider } from "@/lib/auth";
import { THEME_BOOT } from "@/lib/theme";

export const metadata: Metadata = {
  title: { default: "EUNOIA · Elevate Project", template: "%s · EUNOIA" },
  description: "A calm companion for everyday wellbeing.",
};
export const viewport: Viewport = { themeColor: "#F1EEE4", width: "device-width", initialScale: 1, viewportFit: "cover" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" data-theme="light" suppressHydrationWarning>
      <head><script dangerouslySetInnerHTML={{ __html: THEME_BOOT }} /></head>
      <body>
        <AuthProvider>{children}</AuthProvider>
      </body>
    </html>
  );
}
