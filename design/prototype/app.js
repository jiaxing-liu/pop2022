const params = new URLSearchParams(window.location.search);
const pageName = params.get("page") === "explorer" ? "explorer" : "home";
const requestedState = params.get("state") || "preview";
const homePage = document.querySelector("#home-page");
const explorerPage = document.querySelector("#explorer-page");

function text(selector, value) {
  const element = document.querySelector(selector);
  if (element) element.textContent = value;
}

function formatMinus(value) {
  return String(value).replaceAll("-", "−");
}

function buildCoils(fixture, stateName) {
  const list = document.querySelector("#coil-list");
  list.replaceChildren();
  fixture.coils.forEach((coil, index) => {
    const field = document.createElement("div");
    const invalid = stateName === "validation" && index === 3;
    field.className = `coil-field${invalid ? " invalid" : ""}`;
    const inputId = `coil-${index + 1}`;
    const errorId = `${inputId}-error`;
    const shownValue = invalid ? "-2.300000000000000e+2" : coil.current_hat;
    field.innerHTML = `
      <label class="coil-label" for="${inputId}">
        <span class="polarity ${coil.polarity}" aria-hidden="true"></span>
        <span>${coil.id}</span>
      </label>
      <span class="value-wrap">
        <input id="${inputId}" inputmode="decimal" spellcheck="false"
          value="${shownValue}" aria-label="${coil.id} signed normalized current"
          ${invalid ? `aria-invalid="true" aria-describedby="${errorId}"` : ""}>
        <span aria-hidden="true">Î</span>
      </span>
      ${invalid ? `<p id="${errorId}" class="field-error">Outside qualified range −1.88e+2 to −1.12e+2.</p>` : ""}
    `;
    list.append(field);
  });
}

function applyState(fixture, stateName) {
  const state = fixture.states[stateName] || fixture.states.preview;
  const truth = document.querySelector("#truth-banner");
  truth.dataset.tone = state.tone;
  document.body.dataset.state = stateName;
  text("#status-eyebrow", state.eyebrow);
  text("#status-title", state.title);
  text("#status-detail", state.detail);

  const icons = {preview: "◇", info: "↻", success: "✓", warning: "!", danger: "×", neutral: "—"};
  text("#truth-icon", icons[state.tone] || "i");

  const progressTrack = document.querySelector("#progress-track");
  const progressBar = document.querySelector("#progress-bar");
  progressTrack.hidden = state.progress === null;
  if (state.progress !== null) {
    progressTrack.setAttribute("aria-valuemin", "0");
    progressTrack.setAttribute("aria-valuemax", "100");
    progressTrack.setAttribute("aria-valuenow", String(state.progress));
    progressTrack.setAttribute("role", "progressbar");
    progressBar.style.width = `${state.progress}%`;
  }

  document.querySelector("#stale-badge").hidden = !state.stale;
  const cancellationStates = new Set(["queued", "running", "cancelling"]);
  const cancelButton = document.querySelector("#cancel-job");
  cancelButton.hidden = !cancellationStates.has(stateName);
  cancelButton.disabled = stateName === "cancelling";

  const exactButton = document.querySelector("#request-exact");
  const exactHidden = cancellationStates.has(stateName) || stateName === "success" || stateName === "warning";
  exactButton.hidden = exactHidden;
  exactButton.disabled = stateName === "offline" || stateName === "version" || stateName === "validation";
  const exactLabels = {
    offline: "Origin unavailable",
    version: "Refresh required",
    validation: "Correct invalid input",
  };
  exactButton.textContent = exactLabels[stateName] || (new Set(["nonconverged", "topology", "timed_out", "interrupted", "integrity", "cancelled"]).has(stateName)
    ? "Retry exact solve" : "Request exact solve");

  const exactResult = stateName === "success" || stateName === "warning";
  const plotBadge = document.querySelector("#plot-model-badge");
  plotBadge.className = `badge ${exactResult ? "" : "badge-preview"}`;
  const plotLabels = {integrity: "Unverified prior geometry"};
  plotBadge.textContent = plotLabels[stateName] || (exactResult ? "Exact equilibrium" : state.stale ? "Stale prior geometry" : "Frozen-source preview");

  const overlayStates = new Set(["nonconverged", "topology", "validation", "timed_out", "interrupted", "integrity"]);
  const overlay = document.querySelector("#plot-failure-overlay");
  overlay.toggleAttribute("hidden", !overlayStates.has(stateName));
  text("#plot-failure-title", state.title);

  const warningCount = stateName === "warning" ? 1 : overlayStates.has(stateName) ? 1 : 0;
  text("#warning-count", `${warningCount} warning${warningCount === 1 ? "" : "s"}`);
  document.querySelector("#warning-count").className = `badge${warningCount ? " badge-stale" : ""}`;

  const exportButtons = document.querySelectorAll("[data-export]");
  exportButtons.forEach((button) => {
    button.disabled = !state.export;
    button.setAttribute("aria-disabled", String(!state.export));
  });
  const exportNote = document.querySelector("#export-note");
  exportNote.classList.toggle("success", state.export);
  exportNote.innerHTML = state.export
    ? `<strong>Qualified artifacts</strong><span>Every file binds to result ${fixture.identity.result_id.slice(0, 12)}… and its verified immutable manifest.</span>`
    : "<strong>Exact equilibrium required</strong><span>Preview, failure and stale results cannot be exported as equilibrium data.</span>";

  text("#result-label", exactResult ? "Qualified exact equilibrium" : state.stale ? "Stale prior exact result" : "No exact result for current inputs");
  const resultId = document.querySelector("#result-id");
  resultId.textContent = `${fixture.identity.result_id.slice(0, 14)}…${fixture.identity.result_id.slice(-8)}`;
  resultId.title = fixture.identity.result_id;
  resultId.setAttribute("aria-label", `Result ID ${fixture.identity.result_id}`);
  text("#result-time", exactResult ? "Generated 16 Jul 2026 · 16:00 CST" : "Visible identity is prior/reference provenance");

  buildCoils(fixture, stateName);
}

async function renderExplorer() {
  const response = await fetch("/design/fixtures/explorer-states.json", {cache: "no-store"});
  if (!response.ok) throw new Error(`fixture load failed: ${response.status}`);
  const fixture = await response.json();
  const stateName = Object.hasOwn(fixture.states, requestedState) ? requestedState : "preview";

  document.title = `${fixture.identity.case_id} · OpenFusionLab Explorer`;
  document.querySelector(".site-header nav").setAttribute("aria-label", "Primary navigation; Explorer is protected compute");
  document.querySelector(".nav-explorer").setAttribute("aria-current", "page");
  document.querySelectorAll("[data-value='axis-r']").forEach((node) => { node.textContent = fixture.geometry.axis.R_hat; });
  document.querySelectorAll("[data-value='axis-z']").forEach((node) => { node.textContent = formatMinus(fixture.geometry.axis.Z_hat); });
  text("#metric-residual", formatMinus(fixture.diagnostics.residual));
  text("#metric-rank", fixture.diagnostics.matrix_rank);
  text("#metric-condition", formatMinus(fixture.diagnostics.condition_number));
  text("#metric-current", `${formatMinus(fixture.diagnostics.plasma_current_hat)} Î`);
  text("#metric-grid", `${fixture.grid.shape_ZR[0]} × ${fixture.grid.shape_ZR[1]} (Z,R)`);
  text("#metric-kappa", fixture.geometry.elongation);
  text("#metric-delta", `${fixture.geometry.upper_triangularity} / ${fixture.geometry.lower_triangularity}`);
  text("#model-name", fixture.identity.model);
  applyState(fixture, stateName);
}

async function main() {
  if (pageName === "explorer") {
    explorerPage.hidden = false;
    await renderExplorer();
  } else {
    homePage.hidden = false;
    document.title = "OpenFusionLab — Solov'ev Equilibrium Explorer";
  }
  await document.fonts.ready;
  document.documentElement.dataset.ready = "true";
}

main().catch((error) => {
  document.documentElement.dataset.ready = "error";
  console.error(error);
});
