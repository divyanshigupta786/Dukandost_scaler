/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  async rewrites() {
    // On Vercel Services, top-level vercel.json routes /api/* directly to the backend service.
    // For local standalone `next dev`, use BACKEND_URL if set or fall back to localhost:8000.
    if (process.env.VERCEL) {
      return [];
    }
    const backendUrl = process.env.BACKEND_URL || 'http://127.0.0.1:8000';
    return [
      {
        source: '/api/:path*',
        destination: `${backendUrl}/api/:path*`,
      },
    ];
  },
};

export default nextConfig;
