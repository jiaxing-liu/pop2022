export interface RuntimeConfig {
  apiOrigin: string;
}

export function parseApiOrigin(value: string, production: boolean): string {
  let parsed: URL;
  try {
    parsed = new URL(value);
  } catch {
    throw new Error("VITE_OFL_API_ORIGIN must be an absolute URL");
  }
  if (parsed.origin !== parsed.href.replace(/\/$/, "")) {
    throw new Error("VITE_OFL_API_ORIGIN must contain only an origin");
  }
  if (production && parsed.protocol !== "https:") {
    throw new Error("Production API origin must use HTTPS");
  }
  if (!production && !["http:", "https:"].includes(parsed.protocol)) {
    throw new Error("API origin must use HTTP or HTTPS");
  }
  return parsed.origin;
}

export function runtimeConfig(): RuntimeConfig {
  const configured = import.meta.env.VITE_OFL_API_ORIGIN || "https://api.openfusionlab.com";
  return {
    apiOrigin: parseApiOrigin(configured, import.meta.env.PROD),
  };
}
