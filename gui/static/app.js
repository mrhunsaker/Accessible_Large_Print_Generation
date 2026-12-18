const state = {
  filters: [],
  presets: {},
  selected: new Set(),
  referenceData: null,
  sequence: 0,
  debounce: null,
  result: null,
};

const byId = (id) => document.getElementById(id);

const sampleMarkdown = `# Chapter One

This   is a test paragraph with -- an en dash issue and a "quoted phrase".

12

A13

1. Who killed Cock Robin?

a. the Sparrow b. the Fly c. the Fish d. the Beetle
`;

async function request(url, options = {}) {
  const response = await fetch(url, options);
  const contentType = response.headers.get("content-type") || "";
  let data;
  if (contentType.includes("application/json")) {
    data = await response.json();
  } else {
    data = await response.text();
  }
  if (!response.ok) {
    const message = data && data.error ? data.error : `Request failed (${response.status})`;
    throw new Error(message);
  }
  return { response, data };
}

function jsonOptions(payload) {
  return {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  };
}

function showError(message) {
  const error = byId("form-error");
  error.textContent = message;
  error.hidden = false;
}

function clearError() {
  byId("form-error").hidden = true;
  byId("form-error").textContent = "";
}

function setBusy(busy) {
  byId("run-pipeline").disabled = busy;
  byId("main-content").setAttribute("aria-busy", busy ? "true" : "false");
}

function selectedPreview() {
  const selected = document.querySelector('input[name="preview-mode"]:checked');
  return selected ? selected.value : "html";
}

function selectedFilters() {
  return state.filters.filter((filter) => state.selected.has(filter.id)).map((filter) => filter.id);
}

function currentOptions() {
  return {
    translation: byId("translation").value,
    list_mode: byId("list-mode").value,
    fill_in_length: Number(byId("fill-in-length").value),
  };
}

function payloadForPipeline(preview = selectedPreview()) {
  const payload = {
    markdown: byId("markdown-input").value,
    filters: selectedFilters(),
    options: currentOptions(),
    preview,
    include_impact: true,
  };
  if (byId("reference-choice").value === "custom" && state.referenceData) {
    payload.reference = state.referenceData;
  }
  return payload;
}

function renderFilters() {
  const container = byId("filter-list");
  container.replaceChildren();
  for (const filter of state.filters) {
    const label = document.createElement("label");
    label.className = "filter-item";
    label.htmlFor = `filter-${filter.id}`;
    const checkbox = document.createElement("input");
    checkbox.type = "checkbox";
    checkbox.id = `filter-${filter.id}`;
    checkbox.name = "filters";
    checkbox.value = filter.id;
    checkbox.addEventListener("change", () => {
      if (checkbox.checked) {
        state.selected.add(filter.id);
      } else {
        state.selected.delete(filter.id);
      }
      byId("pipeline-preset").value = "custom";
      scheduleRun();
    });
    const text = document.createElement("span");
    const name = document.createElement("strong");
    name.textContent = filter.name;
    const description = document.createElement("span");
    description.className = "filter-description";
    description.textContent = filter.description;
    text.append(name, description);
    label.append(checkbox, text);
    container.append(label);
  }
}

function applyPreset(name) {
  const filters = state.presets[name] || [];
  state.selected = new Set(filters);
  for (const checkbox of document.querySelectorAll('#filter-list input[type="checkbox"]')) {
    checkbox.checked = state.selected.has(checkbox.value);
  }
  byId("pipeline-preset").value = name;
}

function renderWarnings(warnings) {
  const container = byId("warnings");
  container.replaceChildren();
  if (!byId("show-warnings").checked || !warnings || warnings.length === 0) {
    container.hidden = true;
    return;
  }
  const heading = document.createElement("h3");
  heading.textContent = "Accessibility and pipeline warnings";
  const list = document.createElement("ul");
  for (const warning of warnings) {
    const item = document.createElement("li");
    item.textContent = warning;
    list.append(item);
  }
  container.append(heading, list);
  container.hidden = false;
}

function previewDocument(html) {
  const policy = '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; img-src data:; style-src \'unsafe-inline\'">';
  if (html.includes("<head>")) {
    return html.replace("<head>", `<head>${policy}`);
  }
  return policy + html;
}

function renderImpact(results) {
  const container = byId("impact-list");
  container.replaceChildren();
  if (!results || results.length === 0) {
    const message = document.createElement("p");
    message.textContent = "No isolated filter results were requested.";
    container.append(message);
    return;
  }
  for (const result of results) {
    const details = document.createElement("details");
    const summary = document.createElement("summary");
    summary.textContent = `${result.name}: ${result.changed ? "changed" : "no textual change"}`;
    const output = document.createElement("pre");
    output.textContent = result.diff || "No textual difference from the unfiltered conversion.";
    details.append(summary, output);
    container.append(details);
  }
}

function renderResult(result, preview) {
  state.result = result;
  byId("preview-status").textContent = `Pipeline complete: ${result.filters.length} filter(s) applied.`;
  renderWarnings(result.warnings);
  renderImpact(result.filter_results);

  byId("rendered-preview").hidden = preview !== "html";
  byId("plain-preview").hidden = preview !== "plain";
  byId("native-preview").hidden = preview !== "native";
  byId("diff-preview-mobile").hidden = preview !== "diff";

  if (preview === "html") {
    byId("rendered-preview").srcdoc = previewDocument(result.html);
  }
  if (preview === "plain") {
    byId("plain-preview").textContent = result.plain;
  }
  if (preview === "native") {
    byId("native-preview").textContent = result.native || "Native AST output was not returned.";
  }
  if (preview === "diff") {
    byId("diff-preview-mobile").textContent = result.diff;
  }
  byId("diff-preview").textContent = result.diff || "No textual differences.";
  document.body.classList.toggle("highlight-changes", byId("highlight-changes").checked);
}

async function runPipeline(activatePreview = false) {
  const sequence = ++state.sequence;
  clearError();
  setBusy(true);
  byId("preview-status").textContent = "Running Pandoc and the selected Lua filters…";
  try {
    const preview = selectedPreview();
    const { data } = await request("/api/transform", jsonOptions(payloadForPipeline(preview)));
    if (sequence !== state.sequence) {
      return;
    }
    renderResult(data, preview);
    if (activatePreview) {
      activateLayout("preview");
    }
  } catch (error) {
    if (sequence === state.sequence) {
      showError(error.message);
      byId("preview-status").textContent = "The pipeline could not complete.";
    }
  } finally {
    if (sequence === state.sequence) {
      setBusy(false);
    }
  }
}

function scheduleRun() {
  if (!byId("auto-run").checked) {
    return;
  }
  clearTimeout(state.debounce);
  state.debounce = setTimeout(() => runPipeline(false), 450);
}

function activateLayout(name, focusTab = false) {
  const tabs = Array.from(document.querySelectorAll('[role="tab"]'));
  for (const tab of tabs) {
    const selected = tab.id === `tab-${name}`;
    tab.setAttribute("aria-selected", selected ? "true" : "false");
    tab.tabIndex = selected ? 0 : -1;
    const panel = byId(tab.getAttribute("aria-controls"));
    panel.hidden = !selected;
    if (selected && focusTab) {
      tab.focus();
    }
  }
}

function setupTabs() {
  const tabs = Array.from(document.querySelectorAll('[role="tab"]'));
  for (const tab of tabs) {
    tab.addEventListener("click", () => activateLayout(tab.id.replace("tab-", "")));
    tab.addEventListener("keydown", (event) => {
      const current = tabs.indexOf(tab);
      let next = null;
      if (event.key === "ArrowRight") next = (current + 1) % tabs.length;
      if (event.key === "ArrowLeft") next = (current - 1 + tabs.length) % tabs.length;
      if (event.key === "Home") next = 0;
      if (event.key === "End") next = tabs.length - 1;
      if (next !== null) {
        event.preventDefault();
        activateLayout(tabs[next].id.replace("tab-", ""), true);
      }
    });
  }
}

function resetSettings() {
  applyPreset("large-print");
  byId("translation").value = "UEB";
  byId("list-mode").value = "auto";
  byId("fill-in-length").value = "8";
  byId("output-format").value = "html";
  byId("reference-choice").value = "checked-in";
  byId("custom-reference-field").hidden = true;
  byId("theme").value = "system";
  document.documentElement.dataset.theme = "system";
  byId("auto-run").checked = true;
  byId("highlight-changes").checked = true;
  byId("show-warnings").checked = true;
  byId("reduce-motion").checked = false;
  document.body.classList.remove("reduce-motion", "highlight-changes");
  const htmlPreview = document.querySelector('input[name="preview-mode"][value="html"]');
  htmlPreview.checked = true;
  clearError();
  scheduleRun();
}

async function downloadOutput() {
  clearError();
  if (byId("reference-choice").value === "custom" && !state.referenceData) {
    showError("Choose a custom reference file before downloading.");
    return;
  }
  const payload = payloadForPipeline();
  payload.format = byId("output-format").value;
  try {
    const response = await fetch("/api/download", jsonOptions(payload));
    if (!response.ok) {
      const data = await response.json();
      throw new Error(data.error || `Download failed (${response.status})`);
    }
    const blob = await response.blob();
    const disposition = response.headers.get("content-disposition") || "";
    const match = disposition.match(/filename="([^"]+)"/);
    const filename = match ? match[1] : `large-print-output.${payload.format}`;
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    document.body.append(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
    byId("preview-status").textContent = `Download prepared: ${filename}`;
  } catch (error) {
    showError(error.message);
  }
}

async function runUtility(button) {
  const input = button.dataset.utilityInput ? byId(button.dataset.utilityInput) : null;
  const param = button.dataset.utilityParam ? byId(button.dataset.utilityParam) : null;
  const param2 = button.dataset.utilityParam2 ? byId(button.dataset.utilityParam2) : null;
  const payload = {
    action: button.dataset.utilityAction,
    input: input ? input.value : "",
    param: param ? param.value : "",
    param2: param2 ? param2.value : "",
    options: currentOptions(),
  };
  byId("utility-status").textContent = "Running Lua utility…";
  try {
    const { data } = await request("/api/utilities", jsonOptions(payload));
    byId("utility-output").value = data.output;
    byId("utility-status").textContent = "Utility complete.";
    clearError();
  } catch (error) {
    byId("utility-status").textContent = "Utility failed.";
    showError(error.message);
  }
}

function readMarkdownFile(event) {
  const file = event.target.files[0];
  if (!file) return;
  if (file.size > 1024 * 1024) {
    showError("The Markdown file exceeds the 1 MiB input limit.");
    return;
  }
  const reader = new FileReader();
  reader.addEventListener("load", () => {
    byId("markdown-input").value = String(reader.result || "");
    clearError();
    scheduleRun();
  });
  reader.addEventListener("error", () => showError("The Markdown file could not be read."));
  reader.readAsText(file);
}

function readReferenceFile(event) {
  const file = event.target.files[0];
  if (!file) {
    state.referenceData = null;
    return;
  }
  if (!/\.(odt|docx)$/i.test(file.name)) {
    showError("Reference files must be ODT or DOCX.");
    return;
  }
  if (file.size > 8 * 1024 * 1024) {
    showError("The reference file exceeds the 8 MiB limit.");
    return;
  }
  const reader = new FileReader();
  reader.addEventListener("load", () => {
    state.referenceData = { name: file.name, data_base64: String(reader.result || "") };
    clearError();
  });
  reader.addEventListener("error", () => showError("The reference file could not be read."));
  reader.readAsDataURL(file);
}

function setupEvents() {
  byId("pipeline-form").addEventListener("submit", (event) => {
    event.preventDefault();
    runPipeline(true);
  });
  byId("download-output").addEventListener("click", downloadOutput);
  byId("reset-settings").addEventListener("click", resetSettings);
  byId("markdown-input").addEventListener("input", scheduleRun);
  byId("markdown-file").addEventListener("change", readMarkdownFile);
  byId("reference-file").addEventListener("change", readReferenceFile);
  byId("reference-choice").addEventListener("change", () => {
    byId("custom-reference-field").hidden = byId("reference-choice").value !== "custom";
  });
  byId("pipeline-preset").addEventListener("change", () => {
    applyPreset(byId("pipeline-preset").value);
    scheduleRun();
  });
  for (const id of ["translation", "list-mode", "fill-in-length", "output-format"]) {
    byId(id).addEventListener("change", scheduleRun);
  }
  for (const radio of document.querySelectorAll('input[name="preview-mode"]')) {
    radio.addEventListener("change", scheduleRun);
  }
  byId("auto-run").addEventListener("change", scheduleRun);
  byId("show-warnings").addEventListener("change", () => {
    if (state.result) renderWarnings(state.result.warnings);
  });
  byId("highlight-changes").addEventListener("change", () => {
    document.body.classList.toggle("highlight-changes", byId("highlight-changes").checked);
  });
  byId("reduce-motion").addEventListener("change", () => {
    document.body.classList.toggle("reduce-motion", byId("reduce-motion").checked);
  });
  byId("theme").addEventListener("change", () => {
    document.documentElement.dataset.theme = byId("theme").value;
  });
  for (const button of document.querySelectorAll("[data-utility-action]")) {
    button.addEventListener("click", () => runUtility(button));
  }
}

async function initialize() {
  setupTabs();
  setupEvents();
  byId("markdown-input").value = sampleMarkdown;
  try {
    const { data } = await request("/api/filters");
    state.filters = data.filters;
    state.presets = data.presets;
    renderFilters();
    applyPreset("large-print");
  } catch (error) {
    showError(`Could not load the filter registry: ${error.message}`);
  }
}

document.addEventListener("DOMContentLoaded", initialize);
