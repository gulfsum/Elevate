// Builds the browser-only clickable preview (frontend/demo) from the real app pages.
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import path from "node:path";

const r = (p: string) => path.resolve(import.meta.dirname, p);
export default defineConfig({
  root: r("demo"),
  base: "./",
  plugins: [react()],
  resolve: {
    alias: [
      { find: "next/link", replacement: r("demo/shims/link.tsx") },
      { find: "next/navigation", replacement: r("demo/shims/nav.ts") },
      { find: "@", replacement: r("src") },
    ],
  },
  define: { "process.env.NEXT_PUBLIC_API_URL": '""', "process.env.NEXT_PUBLIC_CLIENT": '""', "process.env.NODE_ENV": '"production"' },
  build: { outDir: r("demo/dist"), emptyOutDir: true, assetsInlineLimit: 0 },
});
