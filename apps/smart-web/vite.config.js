import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The FastAPI backend runs on :8000; the proxy avoids CORS during development.
const API = process.env.VITE_API_TARGET || "http://localhost:8000";

export default defineConfig({
  plugins: [react()],
  server: { port: 5175, proxy: { "/api": API } },
  preview: { port: 4175, proxy: { "/api": API } },
  build: { chunkSizeWarningLimit: 1500 },
});
