import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  server: {
    // Pass every request that starts with /api on to the Python API.
    // The end-to-end tests set API_URL, because they start their own API.
    proxy: { "/api": process.env.API_URL ?? "http://127.0.0.1:8000" },
  },
});
