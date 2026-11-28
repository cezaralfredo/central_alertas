/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  output: "standalone",
  async rewrites() {
    const internalApi = process.env.INTERNAL_API_URL || "http://localhost:8000";
    return [
      {
        source: "/api/:path*",
        destination: `${internalApi}/api/:path*`,
      },
      {
        source: "/docs",
        destination: `${internalApi}/docs`,
      },
      {
        source: "/openapi.json",
        destination: `${internalApi}/openapi.json`,
      },
      {
        source: "/health",
        destination: `${internalApi}/health`,
      },
    ];
  },
};

export default nextConfig;
