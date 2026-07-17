import { readFileSync } from "node:fs";
import { fileURLToPath, URL } from "node:url";

import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

function assetNamespace(): string {
  const packageDocument = JSON.parse(
    readFileSync(fileURLToPath(new URL("./package.json", import.meta.url)), "utf8"),
  ) as { version?: unknown };
  if (typeof packageDocument.version !== "string" || !/^\d+\.\d+\.\d+$/.test(packageDocument.version)) {
    throw new Error("web package version must be an exact semantic version");
  }
  return `v${packageDocument.version}`;
}

function apiOrigin(command: "build" | "serve"): string {
  const candidate = process.env.VITE_OFL_API_ORIGIN ?? "https://api.openfusionlab.com";
  const parsed = new URL(candidate);
  if (parsed.origin !== parsed.href.replace(/\/$/, "")) {
    throw new Error("VITE_OFL_API_ORIGIN must contain only an origin");
  }
  if (command === "build" && parsed.protocol !== "https:") {
    throw new Error("Production API origin must use HTTPS");
  }
  if (command === "serve" && !["http:", "https:"].includes(parsed.protocol)) {
    throw new Error("Development API origin must use HTTP or HTTPS");
  }
  return parsed.origin;
}

export default defineConfig(({ command }) => ({
  plugins: [
    react(),
    {
      name: "openfusionlab-csp-origin",
      transformIndexHtml(html) {
        return html.replaceAll("__OFL_API_ORIGIN__", apiOrigin(command));
      },
    },
  ],
  resolve: {
    alias: {
      "@": fileURLToPath(new URL("./src", import.meta.url)),
    },
  },
  server: {
    fs: {
      allow: [fileURLToPath(new URL("..", import.meta.url))],
    },
  },
  build: {
    target: "es2022",
    sourcemap: true,
    assetsInlineLimit: 0,
    manifest: true,
    rollupOptions: {
      output: {
        entryFileNames: `assets/${assetNamespace()}/[name]-[hash].js`,
        chunkFileNames: `assets/${assetNamespace()}/[name]-[hash].js`,
        assetFileNames: `assets/${assetNamespace()}/[name]-[hash][extname]`,
      },
    },
  },
  test: {
    environment: "jsdom",
    setupFiles: ["./tests/setup.ts"],
    include: ["tests/unit/**/*.test.{ts,tsx}"],
  },
}));
