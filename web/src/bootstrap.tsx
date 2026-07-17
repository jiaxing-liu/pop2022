import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";

import { ApiClient } from "@/api/client";
import { App } from "@/app/App";
import { runtimeConfig } from "@/config";

export function mountApplication(): void {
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
