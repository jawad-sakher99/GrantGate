import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

const api = {
  target: process.env.API_PROXY_TARGET || "http://localhost:18000",
  // The Host header is kept, so Django builds redirect URLs for the web origin.
  changeOrigin: false,
};

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: { "/api": api, "/oidc": api },
    // File events do not cross the Windows bind mount.
    watch: { usePolling: true },
  },
});
