import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  server: {
    // Pass every request that starts with /api on to the Python API
    proxy: { "/api": "http://127.0.0.1:8000" },
  },
});
