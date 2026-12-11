/** @type {import('next').NextConfig} */

// 'unsafe-eval' is required by Next.js dev-server HMR; never needed in production.
const isDev = process.env.NODE_ENV !== "production";

const csp = [
  "default-src 'self'",
  isDev
    ? "script-src 'self' 'unsafe-inline' 'unsafe-eval'"
    : "script-src 'self' 'unsafe-inline'",
  "style-src 'self' 'unsafe-inline'",
  "img-src 'self' data: https:",
  "font-src 'self' data:",
  "connect-src 'self'",
  "object-src 'none'",
  "base-uri 'self'",
  "frame-ancestors 'none'",
].join("; ");

const nextConfig = {
  // images.remotePatterns: add specific hostnames here when known.
  // Wildcard hostnames are not allowed — they expose the optimizer to SSRF.

  // standalone output bundles all runtime dependencies for the Docker image.
  output: "standalone",

  // sanitize-html depends on htmlparser2 (ESM-only); skip webpack bundling and
  // let Node.js resolve it natively in Server Components.
  // (Next.js 14 uses experimental.serverComponentsExternalPackages; renamed in v15)
  experimental: {
    serverComponentsExternalPackages: ["sanitize-html"],
  },

  async headers() {
    return [
      {
        source: "/(.*)",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
          { key: "X-Frame-Options", value: "DENY" },
          { key: "Content-Security-Policy", value: csp },
        ],
      },
    ];
  },
};

module.exports = nextConfig;
