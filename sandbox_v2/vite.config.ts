import { defineConfig } from "vite-plus";
import { svelte } from "@sveltejs/vite-plugin-svelte";
import { fileURLToPath, URL } from "node:url";

export default defineConfig({
  plugins: [svelte()],
  resolve: {
    alias: {
      "#lib": fileURLToPath(new URL("./src/lib", import.meta.url)),
    },
  },
  server: {
    strictPort: true,
    host: "127.0.0.1",
    fs: {
      strict: false,
    },
  },
  build: {
    target: "es2023",
  },
});
