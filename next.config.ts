import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  async redirects() {
    return [
      { source: "/daily/:path*", destination: "/weekly", permanent: true },
      { source: "/hot", destination: "/", permanent: true },
    ];
  },
};

export default nextConfig;
