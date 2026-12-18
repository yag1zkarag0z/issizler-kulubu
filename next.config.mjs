const dev = process.env.NODE_ENV === "development";
const services = process.env.VERCEL === "1";
export default {
  devIndicators: false,
  allowedDevOrigins: ["127.0.0.1", "localhost"],
  ...(services
    ? {}
    : dev
      ? {
          async rewrites() {
            return [
              {
                source: "/api/:path*",
                destination: "http://127.0.0.1:8000/api/:path*",
              },
            ];
          },
        }
      : { output: "export" }),
};
