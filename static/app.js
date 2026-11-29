"use strict";

const API = "/api/v1";

// One entry per hazard: where to fetch a district's current level and which
// columns to show. Each `fetch` returns { level, data_until, rule, disclaimer, ... }.
const HAZARDS = {
  drought: {
    title: "Drought",
    fetch: (district) => getJson(`${API}/hazards/drought/${district}`),
    columns: [
      { label: "Last 30 days", value: (r) => mm(r.rain_total_mm) },
      { label: "Normal", value: (r) => mm(r.normal_mm) },
      { label: "Past years as dry", value: (r) => percent(r.percentile) },
    ],
  },
  rainfall: {
    title: "Heavy rainfall",
    // Yesterday's entry from the history endpoint: the 3 days ending yesterday.
    fetch: async (district) => {
      const day = kigaliYesterday();
      const body = await getJson(
        `${API}/hazards/rainfall/${district}/history?start=${day}&end=${day}`
      );
      return { ...body, ...body.days[0] };
    },
    columns: [
      { label: "Last 3 days", value: (r) => mm(r.rain_total_mm) },
      { label: "Yesterday", value: (r) => mm(r.rain_mm) },
    ],
  },
};

const el = (id) => document.getElementById(id);

document.addEventListener("DOMContentLoaded", async () => {
  el("query").addEventListener("submit", onSubmit);
  el("select-all").addEventListener("click", () => setAllChecked(true));
  el("clear-all").addEventListener("click", () => setAllChecked(false));
  el("provinces").addEventListener("change", updateCount);

  try {
    renderProvinces(await getJson(`${API}/districts`));
    updateCount();
  } catch (error) {
    el("provinces").textContent = `Could not load districts: ${error.message}`;
  }
});

// ---- District checkboxes -------------------------------------------------

function renderProvinces(provinces) {
  const container = el("provinces");
  container.replaceChildren(
    ...provinces.map(({ name, districts }) => {
      const group = document.createElement("fieldset");
      const legend = document.createElement("legend");
      legend.textContent = name;
      group.append(legend, ...districts.map((d) => checkbox(d, name)));
      return group;
    })
  );
}

function checkbox(district, province) {
  const label = document.createElement("label");
  const input = document.createElement("input");
  input.type = "checkbox";
  input.name = "district";
  input.value = district;
  input.dataset.province = province;
  label.append(input, ` ${titleCase(district)}`);
  return label;
}

function districtInputs() {
  return [...document.querySelectorAll('input[name="district"]')];
}

function setAllChecked(checked) {
  districtInputs().forEach((input) => (input.checked = checked));
  updateCount();
}

function updateCount() {
  const count = districtInputs().filter((input) => input.checked).length;
  el("selected-count").textContent = `${count} selected`;
}

// ---- Fetching and showing levels -----------------------------------------

async function onSubmit(event) {
  event.preventDefault();
  const selected = districtInputs().filter((input) => input.checked);
  const formError = el("form-error");
  if (selected.length === 0) {
    formError.textContent = "Select at least one district.";
    formError.hidden = false;
    return;
  }
  formError.hidden = true;

  const hazard = HAZARDS[new FormData(event.target).get("hazard")];
  const button = el("show");
  button.disabled = true;
  button.textContent = "Loading…";
  try {
    const rows = await Promise.all(
      selected.map(async (input) => ({
        district: input.value,
        province: input.dataset.province,
        ...(await settle(hazard.fetch(input.value))),
      }))
    );
    renderResults(hazard, rows);
  } finally {
    button.disabled = false;
    button.textContent = "Show levels";
  }
}

/** Never throws: { result } on success, { error } on failure. */
async function settle(promise) {
  try {
    return { result: await promise };
  } catch (error) {
    return { error: error.message };
  }
}

function renderResults(hazard, rows) {
  const firstOk = rows.find((row) => row.result)?.result;
  el("results-title").textContent = hazard.title;
  el("rule").textContent = firstOk?.rule ?? "";
  el("disclaimer").textContent = firstOk?.disclaimer ?? "";

  const headers = ["District", "Province", "Level", ...hazard.columns.map((c) => c.label), "Data until"];
  el("results-head").replaceChildren(...headers.map((h) => cell("th", h)));

  el("results-body").replaceChildren(
    ...rows.map(({ district, province, result, error }) => {
      const tr = document.createElement("tr");
      tr.append(cell("td", titleCase(district)), cell("td", province));
      if (error) {
        const message = cell("td", error);
        message.colSpan = headers.length - 2;
        message.className = "error";
        tr.append(message);
        return tr;
      }
      tr.append(levelCell(result.level));
      hazard.columns.forEach((c) => tr.append(cell("td", c.value(result), "number")));
      tr.append(cell("td", result.data_until));
      return tr;
    })
  );
  el("results").hidden = false;
}

function cell(tag, text, className) {
  const node = document.createElement(tag);
  node.textContent = text;
  if (className) node.className = className;
  return node;
}

function levelCell(level) {
  const badge = document.createElement("span");
  badge.className = `level level-${level}`;
  badge.textContent = level;
  const td = document.createElement("td");
  td.append(badge);
  return td;
}

// ---- Helpers -------------------------------------------------------------

async function getJson(url) {
  const response = await fetch(url);
  if (response.ok) return response.json();
  if (response.status === 503) throw new Error("History not loaded yet");
  throw new Error(`Unavailable (HTTP ${response.status})`);
}

/** Yesterday in Kigali as YYYY-MM-DD (the en-CA locale formats dates that way). */
function kigaliYesterday() {
  const dayMs = 24 * 60 * 60 * 1000;
  return new Intl.DateTimeFormat("en-CA", { timeZone: "Africa/Kigali" }).format(
    Date.now() - dayMs
  );
}

const titleCase = (name) => name.charAt(0).toUpperCase() + name.slice(1);
const mm = (value) => (value == null ? "–" : `${value.toFixed(1)} mm`);
const percent = (value) => (value == null ? "–" : `${value}%`);
