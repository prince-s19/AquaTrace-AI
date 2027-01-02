/** @type {import('next').NextConfig} */
const nextConfig = {
  trailingSlash: true,
  transpilePackages: ["@aicss/react"],
  images: {
    unoptimized: true,
  },
  outputFileTracingIncludes: {
    "/api/chat": ["./public/release/**", "./lib/chat-grounding/**"],
    "/api/health": ["./lib/model-bundle/**"],
    "/api/scenario": ["./lib/model-bundle/**"],
  },
};

export default nextConfig;
