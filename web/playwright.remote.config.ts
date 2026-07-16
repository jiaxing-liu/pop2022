import { defineConfig } from "@playwright/test";

const origin = process.env.OFL_REMOTE_STATIC_ORIGIN ?? "";
const mode = process.env.OFL_REMOTE_MODE ?? "";
const report = process.env.OFL_REMOTE_REPORT ?? "";
const output = process.env.OFL_REMOTE_OUTPUT ?? "";
const proxyServer = process.env.OFL_REMOTE_PROXY_SERVER ?? "";

if (!["preview", "production", "outage"].includes(mode)) {
  throw new Error("OFL_REMOTE_MODE must be preview, production or outage");
}
const parsed = new URL(origin);
const exactOrigin = parsed.origin === origin && parsed.protocol === "https:" && parsed.port === "";
const previewHost = parsed.hostname === "openfusionlab.pages.dev" || parsed.hostname.endsWith(".openfusionlab.pages.dev");
if (!exactOrigin || (mode === "preview" ? !previewHost : parsed.hostname !== "equilibrium.openfusionlab.com")) {
  throw new Error("remote browser origin is outside the accepted host for this mode");
}
if (report === "" || output === "") throw new Error("remote browser evidence paths are required");
if (proxyServer !== "") {
  const proxy = new URL(proxyServer);
  const loopback = proxy.hostname === "127.0.0.1" || proxy.hostname === "localhost";
  if (proxy.protocol !== "http:" || !loopback || proxy.port === "" || proxy.pathname !== "/" || proxy.search !== "" || proxy.hash !== "" || proxy.username !== "" || proxy.password !== "") {
    throw new Error("OFL_REMOTE_PROXY_SERVER must be an exact loopback HTTP origin");
  }
}

export default defineConfig({
  testDir: "./tests/deployment",
  timeout: 20 * 60_000,
  expect: { timeout: 45_000 },
  fullyParallel: false,
  workers: 1,
  reporter: [["line"], ["json", { outputFile: report }]],
  outputDir: output,
  use: {
    baseURL: origin,
    browserName: "chromium",
    colorScheme: "light",
    locale: "en-US",
    timezoneId: "Asia/Shanghai",
    deviceScaleFactor: 1,
    viewport: { width: 1440, height: 1024 },
    trace: "off",
    screenshot: "off",
    video: "off",
    proxy: proxyServer === "" ? undefined : {
      server: proxyServer,
      bypass: "api.openfusionlab.com",
    },
  },
});
