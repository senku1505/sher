import { defineConfig } from "astro/config";

export default defineConfig({
  site: "https://sher-words.vercel.app",
  build: { inlineStylesheets: "always" },
  // In development the API runs separately on port 8000.
  vite: { server: { proxy: { "/v1": "http://127.0.0.1:8000" } } },
});
