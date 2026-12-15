/** @type {import('next').NextConfig} */
const isExport = process.env.NEXT_OUTPUT === "export";
// API_HOSTPORT is the API's private address on Render (render.yaml); API_ORIGIN wins when set.
const apiOrigin = process.env.API_ORIGIN || (process.env.API_HOSTPORT ? `http://${process.env.API_HOSTPORT}` : "http://localhost:8000");

const securityHeaders = [
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "X-Frame-Options", value: "DENY" },
  { key: "Referrer-Policy", value: "no-referrer" },
  { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
];

const nextConfig = {
  reactStrictMode: true,
  poweredByHeader: false,
  // Static export powers the native (Capacitor) builds; the web build uses a server with a /api proxy.
  ...(isExport
    ? { output: "export", images: { unoptimized: true } }
    : {
        async rewrites() {
          return [{ source: "/api/:path*", destination: `${apiOrigin}/api/:path*` }];
        },
        async headers() {
          return [{ source: "/:path*", headers: securityHeaders }];
        },
      }),
};

export default nextConfig;
