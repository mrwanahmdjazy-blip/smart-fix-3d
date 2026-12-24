import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    host: "127.0.0.1",
    port: 5173,
    proxy: {
      // xfwd passes the real client IP to the API (per-user rate limits, audit logs).
      "/api": { target: "http://127.0.0.1:8000", changeOrigin: true, xfwd: true },
      "/static": { target: "http://127.0.0.1:8000", changeOrigin: true, xfwd: true },
    },
  },
  build: {
    target: "es2020",
    sourcemap: false,
    chunkSizeWarningLimit: 1100,
    rollupOptions: {
      output: {
        manualChunks: {
          three: ["three", "@react-three/fiber"],
        },
      },
    },
  },
});
