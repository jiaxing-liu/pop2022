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

function currentPolarity(currentHat) {
  return Number(currentHat) < 0 ? "negative" : "positive";
}

const SVG_NS = "http://www.w3.org/2000/svg";

function svgElement(name, attributes = {}) {
  const element = document.createElementNS(SVG_NS, name);
  for (const [key, value] of Object.entries(attributes)) element.setAttribute(key, String(value));
  return element;
}

function plotMapper(plot) {
  const [rMin, rMax] = plot.R_hat;
  const [zMin, zMax] = plot.Z_hat;
  const [xMin, xMax] = plot.svg.x;
  const [yAtZMin, yAtZMax] = plot.svg.y;
  return ([rHat, zHat]) => [
    xMin + ((rHat - rMin) / (rMax - rMin)) * (xMax - xMin),
    yAtZMin + ((zHat - zMin) / (zMax - zMin)) * (yAtZMax - yAtZMin),
  ];
}

function pathData(points, mapPoint) {
  return `${points.map((point, index) => {
    const [mappedX, mappedY] = mapPoint(point);
    const x = Math.round(mappedX * 2) / 2;
    const y = Math.round(mappedY * 2) / 2;
    return `${index === 0 ? "M" : "L"}${x.toFixed(1)} ${y.toFixed(1)}`;
  }).join(" ")} Z`;
}

function renderPlot(fixture, geometry) {
  const mapPoint = plotMapper(geometry.plot);
  const contours = document.querySelector("#flux-contours");
  contours.replaceChildren();
  for (const contour of geometry.flux_contours) {
    const path = svgElement("path", {
      d: pathData(contour.points_hat, mapPoint),
      "data-flux-fraction": contour.fraction,
      "data-psi-hat": contour.psi_hat,
    });
    contours.append(path);
  }

  document.querySelector("#lcfs-path").setAttribute("d", pathData(geometry.lcfs.points_hat, mapPoint));
  document.querySelector("#matching-path").setAttribute("d", pathData(geometry.matching_surface.points_hat, mapPoint));

  const axis = fixture.geometry.axis;
  const [mappedAxisX, mappedAxisY] = mapPoint([Number(axis.R_hat), Number(axis.Z_hat)]);
  const axisX = Math.round(mappedAxisX * 2) / 2;
  const axisY = Math.round(mappedAxisY * 2) / 2;
  const axisMark = document.querySelector("#axis-mark");
  axisMark.setAttribute("transform", `translate(${axisX.toFixed(1)} ${axisY.toFixed(1)})`);
  axisMark.dataset.rHat = axis.R_hat;
  axisMark.dataset.zHat = axis.Z_hat;

  const xMarks = document.querySelector("#x-marks");
  xMarks.replaceChildren();
  fixture.geometry.x_points.forEach((point, index) => {
    const [mappedX, mappedY] = mapPoint([Number(point.R_hat), Number(point.Z_hat)]);
    const x = Math.round(mappedX * 2) / 2;
    const y = Math.round(mappedY * 2) / 2;
    const group = svgElement("g", {
      class: "x-point-mark",
      transform: `translate(${x.toFixed(1)} ${y.toFixed(1)})`,
      "data-r-hat": point.R_hat,
      "data-z-hat": point.Z_hat,
    });
    group.append(svgElement("path", {d: "M-9 -9L9 9M9 -9L-9 9"}));
    const label = svgElement("text", {x: 14, y: index === 0 ? -7 : 14});
    label.textContent = point.id;
    group.append(label);
    xMarks.append(group);
  });

  const coilKey = document.querySelector("#coil-polarity-key");
  coilKey.replaceChildren();
  const keyLabel = svgElement("text", {class: "coil-key-label", x: 78, y: 29});
  keyLabel.textContent = "PF sign key · positions outside window";
  coilKey.append(keyLabel);
  fixture.coils.forEach((coil, index) => {
    const polarity = currentPolarity(coil.current_hat);
    const group = svgElement("g", {
      class: `coil-key ${polarity}`,
      transform: `translate(${304 + index * 34} 25)`,
      "data-coil-id": coil.id,
      "data-polarity": polarity,
    });
    const title = svgElement("title");
    title.textContent = `${coil.id}: ${polarity} current; position outside field window`;
    group.append(title, svgElement("circle", {cx: 0, cy: 0, r: 7}));
    const number = svgElement("text", {x: 0, y: 20});
    number.textContent = String(index + 1);
    group.append(number);
    coilKey.append(group);
  });
}

function buildCoils(fixture, stateName) {
  const list = document.querySelector("#coil-list");
  list.replaceChildren();
  fixture.coils.forEach((coil, index) => {
    const polarity = currentPolarity(coil.current_hat);
    const field = document.createElement("div");
    const invalid = stateName === "validation" && index === 3;
    field.className = `coil-field${invalid ? " invalid" : ""}`;
    const inputId = `coil-${index + 1}`;
    const errorId = `${inputId}-error`;
    const shownValue = invalid ? "-2.300000000000000e+2" : coil.current_hat;
    field.innerHTML = `
      <label class="coil-label" for="${inputId}">
        <span class="polarity ${polarity}" aria-hidden="true"></span>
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

  const priorEvidence = state.stale || overlayStates.has(stateName);
  const diagnosticContext = exactResult
    ? "Qualified result evidence"
    : priorEvidence ? "Prior qualified-result evidence" : "Frozen reference evidence";
  text("#diagnostic-context", diagnosticContext);
  text("#metric-label", priorEvidence ? "Prior maximum matching error" : exactResult ? "Maximum matching error" : "Reference maximum matching error");
  text("#geometry-label", priorEvidence ? "Prior critical geometry" : exactResult ? "Critical geometry" : "Reference critical geometry");

  const notice = document.querySelector("#state-diagnostic");
  notice.hidden = !state.notice;
  if (state.notice) {
    notice.dataset.tone = state.tone;
    notice.setAttribute("role", state.tone === "danger" ? "alert" : "status");
    text("#state-diagnostic-kind", state.notice.kind);
    text("#state-diagnostic-title", state.notice.code);
    text("#state-diagnostic-label", state.notice.metric_label);
    text("#state-diagnostic-value", formatMinus(state.notice.metric_value));
    text("#state-diagnostic-threshold", formatMinus(state.notice.threshold));
    text("#state-diagnostic-action", state.notice.action);
  }

  const warningCount = state.notice ? 1 : 0;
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

function configureResultCopy(fixture) {
  const button = document.querySelector("#copy-result-id");
  button.dataset.fullResultId = fixture.identity.result_id;
  button.addEventListener("click", async () => {
    const status = document.querySelector("#copy-status");
    try {
      await navigator.clipboard.writeText(fixture.identity.result_id);
      status.textContent = "Full result ID copied.";
    } catch {
      status.textContent = "Copy unavailable; the complete ID remains in the accessible label.";
    }
  });
}

async function renderExplorer() {
  const [stateResponse, plotResponse] = await Promise.all([
    fetch("/design/fixtures/explorer-states.json", {cache: "no-store"}),
    fetch("/design/fixtures/plot-geometry.json", {cache: "no-store"}),
  ]);
  if (!stateResponse.ok) throw new Error(`state fixture load failed: ${stateResponse.status}`);
  if (!plotResponse.ok) throw new Error(`plot fixture load failed: ${plotResponse.status}`);
  const [fixture, plotGeometry] = await Promise.all([stateResponse.json(), plotResponse.json()]);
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
  renderPlot(fixture, plotGeometry);
  configureResultCopy(fixture);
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
  document.querySelector("#app-loading").hidden = true;
  document.documentElement.dataset.ready = "true";
}

main().catch((error) => {
  document.querySelector("#app-loading").hidden = true;
  homePage.hidden = true;
  explorerPage.hidden = true;
  const errorPanel = document.querySelector("#app-error");
  errorPanel.hidden = false;
  errorPanel.focus();
  document.documentElement.dataset.ready = "error";
  console.error(error);
});
