"use strict";

// ProteoView arayüzü: 3Dmol.js (3B görüntüleyici) ve Plotly.js (grafikler) ile.
// Kütüphaneler çalışma anında yüklenir; birincil CDN başarısız olursa yedeği denenir.

const LIBRARIES = {
  Plotly: [
    "https://cdn.plot.ly/plotly-2.35.2.min.js",
    "https://cdnjs.cloudflare.com/ajax/libs/plotly.js/2.35.2/plotly.min.js",
  ],
  $3Dmol: [
    "https://cdn.jsdelivr.net/npm/3dmol@2.0.4/build/3Dmol-min.js",
    "https://3Dmol.org/build/3Dmol-min.js",
  ],
};

const REGION_LABELS = { favored: "Favori", allowed: "İzinli", outlier: "Aykırı" };
const REGION_COLORS = { favored: "#22c55e", allowed: "#f59e0b", outlier: "#ef4444" };
const SOURCE_LABELS = { sample: "örnek", rcsb: "RCSB", upload: "yükleme" };

const state = {
  structures: [],
  current: null,
  detail: null,
  viewer: null,
  compareViewer: null,
  activeTab: "viewer",
  loaded: { rama: null, contacts: null },
  highlighted: [],
  csv: { rama: null, contacts: null },
  sasa: null,
  plotlyReady: false,
  mol3dReady: false,
};

const $ = (selector) => document.querySelector(selector);

// ---------- Yardımcılar ----------

function loadScript(url) {
  return new Promise((resolve, reject) => {
    const script = document.createElement("script");
    script.src = url;
    script.onload = resolve;
    script.onerror = () => reject(new Error(`Yüklenemedi: ${url}`));
    document.head.appendChild(script);
  });
}

async function ensureLibrary(globalName, urls) {
  if (window[globalName]) return true;
  for (const url of urls) {
    try {
      await loadScript(url);
      if (window[globalName]) return true;
    } catch (_error) {
      // yedek adresi dene
    }
  }
  return Boolean(window[globalName]);
}

// Aynı anda birden çok işlem sürebilir; gösterge hepsi bitince kapanır.
let pendingTasks = 0;
async function withLoading(task) {
  pendingTasks += 1;
  $("#loading").classList.remove("hidden");
  try {
    return await task();
  } finally {
    pendingTasks -= 1;
    if (pendingTasks === 0) $("#loading").classList.add("hidden");
  }
}

function emptyNote(text) {
  return [{ text, xref: "paper", yref: "paper", x: 0.5, y: 0.5, showarrow: false }];
}

async function request(path, options = {}) {
  const response = await fetch(path, options);
  if (response.ok) return response;
  let message = `İstek başarısız oldu (HTTP ${response.status}).`;
  let code = null;
  try {
    const body = await response.json();
    if (body.detail && body.detail.message) {
      message = body.detail.message;
      code = body.detail.code;
    }
  } catch (_error) {
    // JSON olmayan yanıt: genel mesaj kalsın
  }
  const error = new Error(message);
  error.code = code;
  throw error;
}

const getJSON = async (path) => (await request(path)).json();
const getText = async (path) => (await request(path)).text();
const postJSON = async (path, body) =>
  (
    await request(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    })
  ).json();

let bannerTimer = null;
function notify(message, kind = "error") {
  const banner = $("#banner");
  banner.textContent = message;
  banner.className = `banner ${kind}`;
  clearTimeout(bannerTimer);
  bannerTimer = setTimeout(() => banner.classList.add("hidden"), 9000);
}

function formatResolution(value) {
  return value === null || value === undefined ? "" : ` · ${value} Å`;
}

// ---------- CSV dışa aktarma ----------

function toCsv(rows) {
  const escape = (value) => {
    const text = String(value);
    return /[",\r\n]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
  };
  return rows.map((row) => row.map(escape).join(",")).join("\r\n");
}

function csvFilename(kind) {
  const name = state.current.pdb_id || state.current.name;
  return `${name.replace(/[\\/:*?"<>|]/g, "_")}_${kind}.csv`;
}

function setCsv(tab, data) {
  state.csv[tab] = data;
  $(`#${tab === "rama" ? "rama" : "contact"}-csv`).disabled = !data;
}

function downloadCsv(tab) {
  const data = state.csv[tab];
  if (!data) return;
  // Baştaki BOM, Excel'in Türkçe karakterleri doğru okumasını sağlar.
  const blob = new Blob(["\uFEFF", toCsv(data.rows)], { type: "text/csv;charset=utf-8" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = data.filename;
  link.click();
  URL.revokeObjectURL(link.href);
}

// ---------- Sağlık durumu ----------

async function checkHealth() {
  try {
    const health = await getJSON("/health");
    $("#health-dot").className = "dot ok";
    $("#health-text").textContent = `Sistem çalışıyor (sürüm ${health.version})`;
  } catch (_error) {
    $("#health-dot").className = "dot err";
    $("#health-text").textContent = "Sisteme ulaşılamıyor";
  }
}

// ---------- Yapı listesi ----------

async function loadSamples() {
  try {
    const samples = await getJSON("/api/samples");
    const box = $("#samples");
    box.replaceChildren();
    for (const sample of samples) {
      const chip = document.createElement("button");
      chip.type = "button";
      chip.className = "chip";
      chip.textContent = sample.pdb_id;
      chip.title = sample.name + (sample.embedded ? " (gömülü)" : "");
      chip.addEventListener("click", () => addFromRcsb(sample.pdb_id, chip));
      box.append(chip);
    }
  } catch (error) {
    notify(error.message);
  }
}

async function loadStructures() {
  state.structures = await getJSON("/api/structures");
  renderStructureList();
  renderCompareSelects();
}

function renderStructureList() {
  const list = $("#structure-list");
  list.replaceChildren();
  for (const structure of state.structures) {
    const item = document.createElement("li");
    const selected = state.current && state.current.id === structure.id;
    item.className = `structure${selected ? " selected" : ""}`;

    const main = document.createElement("button");
    main.type = "button";
    main.className = "structure-main";
    const title = document.createElement("strong");
    title.textContent = structure.pdb_id || structure.name;
    const sub = document.createElement("span");
    const source = SOURCE_LABELS[structure.source] || structure.source;
    sub.textContent = `${source} · ${structure.n_chains} zincir · ${structure.n_residues} kalıntı`;
    main.append(title, sub);
    main.addEventListener("click", () => selectStructure(structure.id));
    item.append(main);

    if (!structure.read_only) {
      const remove = document.createElement("button");
      remove.type = "button";
      remove.className = "structure-delete";
      remove.title = "Yapıyı sil";
      remove.textContent = "Sil";
      remove.addEventListener("click", () => deleteStructure(structure));
      item.append(remove);
    }
    list.append(item);
  }
}

function structureLabel(structure) {
  return `${structure.pdb_id || structure.name} (#${structure.id})`;
}

function renderCompareSelects() {
  for (const selector of ["#cmp-a", "#cmp-b"]) {
    const select = $(selector);
    const previous = select.value;
    select.replaceChildren();
    for (const structure of state.structures) {
      const option = document.createElement("option");
      option.value = String(structure.id);
      option.textContent = structureLabel(structure);
      select.append(option);
    }
    if (previous && [...select.options].some((o) => o.value === previous)) {
      select.value = previous;
    }
  }
  const a = $("#cmp-a");
  const b = $("#cmp-b");
  if (a.value === b.value && b.options.length > 1) {
    b.selectedIndex = (a.selectedIndex + 1) % b.options.length;
  }
}

async function addFromRcsb(pdbId, button) {
  const original = button ? button.textContent : "";
  if (button) {
    button.disabled = true;
    button.textContent = "…";
  }
  try {
    const structure = await withLoading(() => postJSON("/api/structures", { pdb_id: pdbId }));
    await loadStructures();
    await selectStructure(structure.id);
  } catch (error) {
    notify(error.message);
  } finally {
    if (button) {
      button.disabled = false;
      button.textContent = original;
    }
  }
}

async function uploadFile(file) {
  const form = new FormData();
  form.append("file", file);
  try {
    const structure = await withLoading(async () =>
      (await request("/api/structures/upload", { method: "POST", body: form })).json(),
    );
    await loadStructures();
    await selectStructure(structure.id);
  } catch (error) {
    notify(error.message);
  }
}

async function deleteStructure(structure) {
  if (!window.confirm(`${structureLabel(structure)} silinsin mi? Bu yapıya ait karşılaştırmalar da silinir.`)) {
    return;
  }
  try {
    await request(`/api/structures/${structure.id}`, { method: "DELETE" });
    const wasCurrent = state.current && state.current.id === structure.id;
    await loadStructures();
    if (wasCurrent) {
      state.current = null;
      await selectStructure(state.structures[0].id);
    }
  } catch (error) {
    notify(error.message);
  }
}

async function selectStructure(id) {
  try {
    state.current = state.structures.find((s) => s.id === id) || null;
    state.detail = await withLoading(() => getJSON(`/api/structures/${id}`));
    state.loaded = { rama: null, contacts: null };
    state.highlighted = [];
    state.sasa = null;
    setCsv("rama", null);
    setCsv("contacts", null);
    renderStructureList();
    renderMeta();
    populateChainSelects();
    await withLoading(drawViewer);
    await showSasa();
    await refreshActiveTab();
  } catch (error) {
    notify(error.message);
  }
}

function renderMeta() {
  const detail = state.detail;
  if (!detail) return;
  const heading = detail.pdb_id ? `${detail.pdb_id} · ${detail.title || detail.name}` : detail.name;
  $("#meta-title").textContent = heading;
  const method = detail.method ? `${detail.method}` : "yöntem bilinmiyor";
  $("#meta-sub").textContent =
    `${method}${formatResolution(detail.resolution_angstrom)} · ` +
    `${detail.n_chains} zincir · ${detail.n_residues} kalıntı · ${detail.n_atoms} atom`;
}

function populateChainSelects() {
  for (const selector of ["#rama-chain", "#contact-chain"]) {
    const select = $(selector);
    select.replaceChildren();
    const all = document.createElement("option");
    all.value = "";
    all.textContent = "Tüm zincirler";
    select.append(all);
    for (const chain of state.detail.chains) {
      const option = document.createElement("option");
      option.value = chain.chain_id;
      option.textContent = `${chain.chain_id} (${chain.n_residues})`;
      select.append(option);
    }
  }
}

// ---------- 3B görüntüleyici ----------

function bRange(viewer) {
  const values = viewer.selectedAtoms({}).map((atom) => atom.b).filter(Number.isFinite);
  if (!values.length) return { min: 0, max: 1 };
  const min = Math.min(...values);
  const max = Math.max(...values);
  return { min, max: max === min ? min + 1 : max };
}

const residueKey = (chain, seq, icode) => `${chain}|${seq}|${(icode || "").trim()}`;

// Mavi (gömülü) → beyaz → turuncu (açık)
function sasaColor(ratio) {
  const [from, to, t] =
    ratio < 0.5
      ? [[37, 99, 235], [255, 255, 255], ratio * 2]
      : [[255, 255, 255], [249, 115, 22], (ratio - 0.5) * 2];
  const [r, g, b] = from.map((value, i) => Math.round(value + (to[i] - value) * t));
  return (r << 16) + (g << 8) + b;
}

function colorSpec(viewer, colorBy) {
  if (colorBy === "sasa") {
    const sasa = state.sasa;
    if (!sasa) return { color: "gray" };
    return {
      colorfunc: (atom) => {
        const value = sasa.values.get(residueKey(atom.chain, atom.resi, atom.icode));
        return value === undefined ? 0x64748b : sasaColor(value / sasa.max);
      },
    };
  }
  if (colorBy === "chain") return { colorscheme: "chain" };
  if (colorBy === "ss") return { colorscheme: "ssPyMOL" };
  if (colorBy === "bfactor") {
    const range = bRange(viewer);
    return { colorscheme: { prop: "b", gradient: "roygb", min: range.min, max: range.max } };
  }
  return { color: "spectrum" };
}

function buildStyle(viewer, kind, colorBy) {
  const base = { cartoon: {}, stick: {}, sphere: { scale: 0.3 }, line: {} }[kind] || {};
  return { [kind]: { ...base, ...colorSpec(viewer, colorBy) } };
}

function addHighlight(viewer, residue) {
  const selection = { chain: residue.chain_id, resi: residue.res_seq };
  viewer.addStyle(selection, { stick: { color: "yellow", radius: 0.3 } });
  viewer.addLabel(
    `${residue.res_name} ${residue.res_seq}`,
    { fontSize: 12, fontColor: "white", backgroundColor: "black", backgroundOpacity: 0.7 },
    selection,
  );
}

function applyStyle() {
  const viewer = state.viewer;
  if (!viewer) return;
  viewer.setStyle({}, buildStyle(viewer, $("#style-select").value, $("#color-select").value));
  viewer.removeAllLabels();
  for (const residue of state.highlighted) addHighlight(viewer, residue);
  viewer.render();
}

async function drawViewer() {
  if (!state.mol3dReady || !state.current) return;
  if (!state.viewer) {
    state.viewer = $3Dmol.createViewer($("#viewer"), { backgroundColor: "#0b1220" });
  }
  const text = await getText(`/api/structures/${state.current.id}/pdb`);
  const viewer = state.viewer;
  viewer.clear();
  viewer.addModel(text, "pdb");
  applyStyle();
  viewer.zoomTo();
  viewer.render();
}

function highlightResidues(residues) {
  state.highlighted = residues;
  activateTab("viewer");
  applyStyle();
  const first = residues[0];
  if (!first || !state.viewer) return;
  const sameChain = residues.length === 2 && residues[1].chain_id === first.chain_id;
  const target = sameChain
    ? { chain: first.chain_id, resi: [first.res_seq, residues[1].res_seq] }
    : { chain: first.chain_id, resi: first.res_seq };
  state.viewer.zoomTo(target, 600);
}

// ---------- SASA ----------

async function showSasa() {
  const active = $("#color-select").value === "sasa" && Boolean(state.current);
  $("#sasa-panel").classList.toggle("hidden", !active);
  if (!active) return;
  const id = state.current.id;
  if (!state.sasa || state.sasa.id !== id) {
    $("#sasa-summary").textContent = "SASA hesaplanıyor...";
    try {
      const data = await withLoading(() => getJSON(`/api/structures/${id}/sasa`));
      // Beklerken başka yapı seçildiyse eski sonucu kullanma.
      if (state.current.id !== id) return;
      const values = new Map(
        data.residues.map((r) => [residueKey(r.chain_id, r.res_seq, r.icode), r.sasa_angstrom2]),
      );
      const max = Math.max(1, ...data.residues.map((r) => r.sasa_angstrom2));
      state.sasa = { id, data, values, max };
    } catch (error) {
      $("#sasa-summary").textContent = "SASA hesaplanamadı.";
      notify(error.message);
      return;
    }
    applyStyle();
  }
  drawSasa();
}

function drawSasa() {
  const { data, max } = state.sasa;
  $("#sasa-summary").textContent =
    `Toplam SASA ${data.total_angstrom2} Å² · prob ${data.probe_radius_angstrom} Å · ` +
    "mavi: gömülü, turuncu: açık";
  if (!state.plotlyReady) return;
  const residues = data.residues;
  const trace = {
    type: "bar",
    x: residues.map((_r, i) => i),
    y: residues.map((r) => r.sasa_angstrom2),
    text: residues.map((r) => `${r.res_name} ${r.res_seq}${r.icode} (zincir ${r.chain_id})`),
    textposition: "none",
    customdata: residues,
    marker: {
      color: residues.map((r) => `#${sasaColor(r.sasa_angstrom2 / max).toString(16).padStart(6, "0")}`),
    },
    hovertemplate: "%{text}<br>%{y} Å²<extra></extra>",
  };
  const layout = {
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "#0b1220",
    font: { color: "#e2e8f0" },
    xaxis: { title: "Kalıntı dizin no", gridcolor: "#243049" },
    yaxis: { title: "SASA (Å²)", gridcolor: "#243049" },
    margin: { t: 10, r: 10, b: 45, l: 55 },
  };
  const div = $("#sasa-plot");
  Plotly.react(div, [trace], layout, { responsive: true, displaylogo: false });
  if (div.removeAllListeners) div.removeAllListeners("plotly_click");
  div.on("plotly_click", (event) => {
    const residue = event.points[0].customdata;
    if (residue) highlightResidues([residue]);
  });
}

// ---------- Ramachandran ----------

async function loadRamachandran() {
  if (!state.plotlyReady) return;
  const chain = $("#rama-chain").value;
  const key = `${state.current.id}|${chain}`;
  if (state.loaded.rama === key) return;
  const query = chain ? `?chain=${encodeURIComponent(chain)}` : "";
  setCsv("rama", null);
  const filename = csvFilename("ramachandran");
  const data = await withLoading(() =>
    getJSON(`/api/structures/${state.current.id}/ramachandran${query}`),
  );
  drawRamachandran(data);
  const rows = data.points.map((p) => [
    p.chain_id,
    `${p.res_seq}${p.icode.trim()}`,
    p.res_name,
    p.phi_deg,
    p.psi_deg,
    p.region,
  ]);
  setCsv("rama", {
    filename,
    rows: [["chain_id", "res_seq", "res_name", "phi_deg", "psi_deg", "region"], ...rows],
  });
  state.loaded.rama = key;
}

function drawRamachandran(data) {
  const summary = data.summary;
  const percent = summary.total ? Math.round((100 * summary.favored) / summary.total) : 0;
  $("#rama-summary").textContent =
    summary.total === 0
      ? `φ/ψ hesaplanamadı (omurga atomları eksik olabilir; atlanan: ${summary.skipped_residues})`
      : `Toplam ${summary.total} · favori ${summary.favored} (%${percent}) · ` +
        `izinli ${summary.allowed} · aykırı ${summary.outlier} · atlanan ${summary.skipped_residues}`;

  const traces = ["favored", "allowed", "outlier"].map((region) => {
    const points = data.points.filter((p) => p.region === region);
    return {
      type: "scatter",
      mode: "markers",
      name: `${REGION_LABELS[region]} (${points.length})`,
      x: points.map((p) => p.phi_deg),
      y: points.map((p) => p.psi_deg),
      text: points.map((p) => `${p.res_name} ${p.res_seq} (zincir ${p.chain_id})`),
      customdata: points,
      marker: { color: REGION_COLORS[region], size: 8 },
      hovertemplate: "%{text}<br>φ %{x}°, ψ %{y}°<extra></extra>",
    };
  });

  const shapes = data.regions.map((region) => ({
    type: "rect",
    xref: "x",
    yref: "y",
    x0: region.phi_min,
    x1: region.phi_max,
    y0: region.psi_min,
    y1: region.psi_max,
    fillcolor: region.label === "favored" ? "rgba(34,197,94,0.16)" : "rgba(245,158,11,0.09)",
    line: { width: 0 },
    layer: "below",
  }));

  const layout = {
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "#0b1220",
    font: { color: "#e2e8f0" },
    xaxis: { title: "φ (derece)", range: [-180, 180], dtick: 60, gridcolor: "#243049" },
    yaxis: { title: "ψ (derece)", range: [-180, 180], dtick: 60, gridcolor: "#243049" },
    margin: { t: 20, r: 20, b: 60, l: 60 },
    legend: { orientation: "h", y: -0.2 },
    hovermode: "closest",
    shapes,
    annotations: summary.total === 0 ? emptyNote("Gösterilecek φ/ψ açısı yok") : [],
  };

  const div = $("#rama-plot");
  Plotly.react(div, traces, layout, { responsive: true, displaylogo: false });
  if (div.removeAllListeners) div.removeAllListeners("plotly_click");
  div.on("plotly_click", (event) => {
    const point = event.points[0].customdata;
    if (point) highlightResidues([point]);
  });
}

// ---------- Temas haritası ----------

async function loadContacts() {
  if (!state.plotlyReady) return;
  const chain = $("#contact-chain").value;
  const cutoff = $("#cutoff").value;
  const key = `${state.current.id}|${chain}|${cutoff}`;
  if (state.loaded.contacts === key) return;
  const params = new URLSearchParams({ cutoff });
  if (chain) params.set("chain", chain);
  setCsv("contacts", null);
  const filename = csvFilename("temaslar");
  const data = await withLoading(() =>
    getJSON(`/api/structures/${state.current.id}/contact-map?${params}`),
  );
  drawContacts(data);
  const residueLabel = (r) => `${r.chain_id}:${r.res_name} ${r.res_seq}${r.icode.trim()}`;
  const rows = data.contacts.map((c) => [
    residueLabel(data.residues[c.i]),
    residueLabel(data.residues[c.j]),
    c.distance_angstrom,
  ]);
  setCsv("contacts", { filename, rows: [["Kalıntı A", "Kalıntı B", "Mesafe (Å)"], ...rows] });
  state.loaded.contacts = key;
}

function drawContacts(data) {
  $("#contact-summary").textContent =
    data.contacts.length === 0
      ? `Bu eşikte temas yok (≤ ${data.cutoff_angstrom} Å). Eşiği yükseltmeyi deneyin.`
      : `${data.n_residues} kalıntı · ${data.contacts.length} temas (≤ ${data.cutoff_angstrom} Å)`;

  const x = [];
  const y = [];
  const distance = [];
  const text = [];
  const pairs = [];
  for (const contact of data.contacts) {
    const a = data.residues[contact.i];
    const b = data.residues[contact.j];
    const label = `${a.res_name} ${a.res_seq}${a.chain_id} – ${b.res_name} ${b.res_seq}${b.chain_id}`;
    for (const [px, py] of [
      [contact.i, contact.j],
      [contact.j, contact.i],
    ]) {
      x.push(px);
      y.push(py);
      distance.push(contact.distance_angstrom);
      text.push(label);
      pairs.push([contact.i, contact.j]);
    }
  }

  const trace = {
    type: "scattergl",
    mode: "markers",
    x,
    y,
    text,
    customdata: pairs,
    marker: {
      color: distance,
      colorscale: "Viridis",
      reversescale: true,
      size: 5,
      colorbar: { title: "Å" },
    },
    hovertemplate: "%{text}<br>%{marker.color} Å<extra></extra>",
  };
  const layout = {
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "#0b1220",
    font: { color: "#e2e8f0" },
    xaxis: { title: "Kalıntı dizin no", gridcolor: "#243049", range: [-1, data.n_residues] },
    yaxis: {
      title: "Kalıntı dizin no",
      gridcolor: "#243049",
      autorange: "reversed",
      scaleanchor: "x",
    },
    margin: { t: 20, r: 20, b: 60, l: 60 },
    hovermode: "closest",
    annotations: data.contacts.length === 0 ? emptyNote("Temas bulunamadı") : [],
  };

  const div = $("#contact-plot");
  Plotly.react(div, [trace], layout, { responsive: true, displaylogo: false });
  if (div.removeAllListeners) div.removeAllListeners("plotly_click");
  div.on("plotly_click", (event) => {
    const pair = event.points[0].customdata;
    if (pair) highlightResidues([data.residues[pair[0]], data.residues[pair[1]]]);
  });
}

// ---------- Karşılaştırma ----------

function showComparisonResult(comparison) {
  const box = $("#cmp-result");
  box.className = "result";
  box.replaceChildren();
  const lines = [
    ["RMSD", `${comparison.rmsd_angstrom} Å`],
    ["Eşleşen kalıntı", String(comparison.aligned_residues)],
    ["Dizi özdeşliği", `%${(comparison.sequence_identity * 100).toFixed(1)}`],
    ["Zincirler", `A: ${comparison.chain_a} · B: ${comparison.chain_b}`],
  ];
  for (const [label, value] of lines) {
    const line = document.createElement("div");
    const strong = document.createElement("strong");
    strong.textContent = `${label}: `;
    line.append(strong, document.createTextNode(value));
    box.append(line);
  }
}

async function drawComparison(comparison) {
  if (!state.mol3dReady) return;
  if (!state.compareViewer) {
    state.compareViewer = $3Dmol.createViewer($("#compare-viewer"), { backgroundColor: "#0b1220" });
  }
  const [textA, textB] = await Promise.all([
    getText(`/api/structures/${comparison.structure_a_id}/pdb`),
    getText(`/api/comparisons/${comparison.id}/pdb`),
  ]);
  const viewer = state.compareViewer;
  viewer.clear();
  viewer.addModel(textA, "pdb");
  viewer.addModel(textB, "pdb");
  viewer.setStyle({ model: 0 }, { cartoon: { color: "#38bdf8" } });
  viewer.setStyle({ model: 1 }, { cartoon: { color: "#fb923c" } });
  viewer.zoomTo();
  viewer.resize();
  viewer.render();

  const legend = $("#compare-legend");
  legend.replaceChildren();
  const nameA = state.structures.find((s) => s.id === comparison.structure_a_id);
  const nameB = state.structures.find((s) => s.id === comparison.structure_b_id);
  const a = document.createElement("span");
  a.className = "a";
  a.textContent = `Mavi: ${nameA ? structureLabel(nameA) : "A"} (referans)`;
  const b = document.createElement("span");
  b.className = "b";
  b.textContent = `Turuncu: ${nameB ? structureLabel(nameB) : "B"} (A'ya hizalanmış)`;
  legend.append(
    a,
    document.createTextNode("  ·  "),
    b,
    document.createTextNode(`  ·  RMSD ${comparison.rmsd_angstrom} Å`),
  );
}

async function runComparison() {
  const button = $("#cmp-run");
  const result = $("#cmp-result");
  const body = {
    structure_a_id: Number($("#cmp-a").value),
    structure_b_id: Number($("#cmp-b").value),
  };
  const chainA = $("#cmp-chain-a").value.trim();
  const chainB = $("#cmp-chain-b").value.trim();
  if (chainA) body.chain_a = chainA;
  if (chainB) body.chain_b = chainB;

  button.disabled = true;
  result.className = "result";
  result.textContent = "Hesaplanıyor...";
  try {
    const comparison = await withLoading(() => postJSON("/api/comparisons", body));
    showComparisonResult(comparison);
    activateTab("compare");
    await withLoading(() => drawComparison(comparison));
  } catch (error) {
    result.className = "result error";
    result.textContent = error.message;
  } finally {
    button.disabled = false;
  }
}

// ---------- Sekmeler ----------

async function refreshActiveTab() {
  if (!state.current) return;
  try {
    if (state.activeTab === "viewer" && state.viewer) {
      state.viewer.resize();
      state.viewer.render();
      // Gizliyken çizilen grafik yanlış boyutta kalmasın.
      if (state.sasa && $("#color-select").value === "sasa" && state.plotlyReady) {
        Plotly.Plots.resize($("#sasa-plot"));
      }
    } else if (state.activeTab === "rama") {
      await loadRamachandran();
    } else if (state.activeTab === "contacts") {
      await loadContacts();
    } else if (state.activeTab === "compare" && state.compareViewer) {
      state.compareViewer.resize();
      state.compareViewer.render();
    }
  } catch (error) {
    notify(error.message);
  }
}

function activateTab(name) {
  state.activeTab = name;
  for (const tab of document.querySelectorAll(".tab")) {
    tab.classList.toggle("active", tab.dataset.tab === name);
  }
  for (const pane of document.querySelectorAll(".tabpane")) {
    pane.classList.toggle("active", pane.id === `tab-${name}`);
  }
  refreshActiveTab();
}

// ---------- Başlatma ----------

function wireEvents() {
  $("#pdb-form").addEventListener("submit", (event) => {
    event.preventDefault();
    const value = $("#pdb-input").value.trim();
    if (value) addFromRcsb(value, $("#pdb-submit"));
  });
  $("#file-input").addEventListener("change", (event) => {
    const [file] = event.target.files;
    if (file) uploadFile(file);
    event.target.value = "";
  });
  for (const tab of document.querySelectorAll(".tab")) {
    tab.addEventListener("click", () => activateTab(tab.dataset.tab));
  }
  $("#style-select").addEventListener("change", applyStyle);
  $("#color-select").addEventListener("change", () => {
    applyStyle();
    showSasa();
  });
  $("#reset-view").addEventListener("click", () => {
    state.highlighted = [];
    applyStyle();
    if (state.viewer) {
      state.viewer.zoomTo();
      state.viewer.render();
    }
  });
  $("#rama-chain").addEventListener("change", refreshActiveTab);
  $("#contact-chain").addEventListener("change", refreshActiveTab);
  $("#cutoff").addEventListener("input", (event) => {
    $("#cutoff-value").textContent = Number(event.target.value).toFixed(1);
  });
  $("#cutoff").addEventListener("change", refreshActiveTab);
  $("#rama-csv").addEventListener("click", () => downloadCsv("rama"));
  $("#contact-csv").addEventListener("click", () => downloadCsv("contacts"));
  $("#cmp-run").addEventListener("click", runComparison);
  window.addEventListener("resize", () => {
    if (state.viewer) state.viewer.resize();
    if (state.compareViewer) state.compareViewer.resize();
  });
}

async function init() {
  wireEvents();
  checkHealth();
  const [plotly, mol3d] = await Promise.all([
    ensureLibrary("Plotly", LIBRARIES.Plotly),
    ensureLibrary("$3Dmol", LIBRARIES.$3Dmol),
  ]);
  state.plotlyReady = plotly;
  state.mol3dReady = mol3d;
  if (!plotly || !mol3d) {
    notify("Görselleştirme kütüphaneleri yüklenemedi. İnternet bağlantınızı kontrol edip sayfayı yenileyin.");
  }
  try {
    await loadSamples();
    await loadStructures();
    if (state.structures.length) await selectStructure(state.structures[0].id);
  } catch (error) {
    notify(error.message);
  }
}

document.addEventListener("DOMContentLoaded", init);
