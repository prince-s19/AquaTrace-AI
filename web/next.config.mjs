/** @type {import('next').NextConfig} */
const nextConfig = {
  trailingSlash: true,
  images: {
    unoptimized: true,
  },
  outputFileTracingIncludes: {
    "/api/chat": ["./public/release/**", "./lib/chat-grounding/**"],
  },
};

export default nextConfig;
