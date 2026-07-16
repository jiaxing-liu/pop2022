import "@fontsource-variable/instrument-sans/wght.css";
import "@fontsource-variable/jetbrains-mono/wght.css";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";

import { ApiClient } from "@/api/client";
import { App } from "@/app/App";
import { runtimeConfig } from "@/config";
import { redirectLegacyOrigin } from "@/legacyOrigin";
import "./styles/app.css";

function mount() {
  const root = document.getElementById("root");
  if (root === null) throw new Error("Application root is missing");
  const client = new ApiClient(runtimeConfig().apiOrigin);
  createRoot(root).render(
    <StrictMode>
      <BrowserRouter>
        <App client={client} />
      </BrowserRouter>
    </StrictMode>,
  );
}

try {
  if (!redirectLegacyOrigin(window.location, (target) => window.location.replace(target))) {
    mount();
  }
} catch (error) {
  const root = document.getElementById("root");
  if (root) {
    root.replaceChildren();
    const main = document.createElement("main");
    main.className = "boot-status";
    main.setAttribute("role", "alert");
    const heading = document.createElement("h1");
    heading.textContent = "OpenFusionLab could not initialize";
    const copy = document.createElement("p");
    copy.textContent = "No calculation has run. Refresh after checking the static-site configuration.";
    main.append(heading, copy);
    root.append(main);
  }
  // The error object may include local configuration, so it is intentionally not logged.
}
