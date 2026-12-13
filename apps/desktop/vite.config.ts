import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Запросы /api уходят на Nroax Core, поэтому CORS не нужен.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 1420,
    strictPort: true,
    allowedHosts: true,
    proxy: { "/api": "http://127.0.0.1:8765" },
    // В Codespaces страница открывается по https (порт 443)
    hmr: process.env.CODESPACES ? { clientPort: 443 } : undefined,
  },
});
