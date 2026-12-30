import {
  buildSearchIndex,
  buildTransitiveTree,
  createFieldMap,
  esc,
  highlightCppLine,
  quickSearch,
  resolveRepo,
} from "./catalog_engine.js";

const PAGE_SIZE = 150;
const state = {
  catalog: null,
  fm: null,
  repo: null,
  searchIndex: [],
  gameFilter: "",
  classFilter: "",
  query: "",
  mode: "lookup",
  matches: [],
  excerpts: new Map(),
  shown: PAGE_SIZE,
  selectedId: null,
  pagefind: null,
  pagefindFailed: false,
  searchSeq: 0,
};

const el = (id) => document.getElementById(id);

function gameBadge(g) {
  if (g === "K1") return "badge badge-k1";
  if (g === "K2") return "badge badge-k2";
  return "badge badge-sh";
}

function populateFilters() {
  const pills = el("game-pills");
  const items = [
    ["", "All"],
    ["SHARED", "Shared K1+K2"],
    ["K1", "K1"],
    ["K2", "K2"],
    ["HAS_SRC", "Has C++ src"],
    ["CROSS", "2+ builds"],
  ];
  pills.innerHTML = items
    .map(([val, lbl]) => `<button type="button" class="pill${state.gameFilter === val ? " active" : ""}" data-g="${val}">${lbl}</button>`)
    .join("");
  pills.querySelectorAll("button").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.gameFilter = btn.dataset.g;
      pills.querySelectorAll("button").forEach((b) => b.classList.toggle("active", b === btn));
      runSearch();
    });
  });

  const clsSel = el("class-filter");
  const sortedCls = state.catalog.classes.filter(Boolean).sort((a, b) => a.localeCompare(b));
  clsSel.innerHTML = `<option value="">All classes (${sortedCls.length})</option>` +
    sortedCls.map((c) => `<option value="${esc(c)}">${esc(c)}</option>`).join("");
  clsSel.value = state.classFilter;
}

async function ensurePagefind() {
  if (state.pagefind) return state.pagefind;
  if (state.pagefindFailed) return null;
  try {
    const pf = await import("./pagefind/pagefind.js");
    await pf.init();
    state.pagefind = pf;
    return pf;
  } catch {
    state.pagefindFailed = true;
    el("query-perf").textContent = "Full-text index unavailable";
    return null;
  }
}

async function runSearch() {
  const seq = ++state.searchSeq;
  state.shown = PAGE_SIZE;
  state.excerpts.clear();
  const q = state.query.trim();
  const t0 = performance.now();

  if (state.mode === "code" && q.length >= 2) {
    const pf = await ensurePagefind();
    if (seq !== state.searchSeq || !pf) return;
    el("query-perf").textContent = "searching…";
    const res = await pf.search(q);
    if (seq !== state.searchSeq) return;
    const top = await Promise.all(res.results.slice(0, 200).map((r) => r.data()));
    if (seq !== state.searchSeq) return;
    const ids = [];
    for (const d of top) {
      const id = Number(d.meta?.id);
      if (Number.isInteger(id) && id >= 0 && state.catalog.rows[id]) {
        ids.push(id);
        state.excerpts.set(id, d.excerpt || "");
      }
    }
    state.matches = ids;
    el("query-perf").textContent = `${ids.length}/${res.results.length} C++ file hits · ${(performance.now() - t0).toFixed(1)} ms (Pagefind)`;
    renderList();
    return;
  }

  state.matches = quickSearch(state.catalog, state.searchIndex, state.fm, {
    query: q,
    gameFilter: state.gameFilter,
    classFilter: state.classFilter,
  });
  el("query-perf").textContent = `${state.matches.length.toLocaleString()} hits · ${(performance.now() - t0).toFixed(1)} ms`;
  renderList();
}

function renderList() {
  const list = el("result-list");
  const fm = state.fm;
  const total = state.matches.length;
  el("result-count").textContent = `${total.toLocaleString()} function${total === 1 ? "" : "s"}`;
  const slice = state.matches.slice(0, state.shown);
  list.innerHTML = slice.map((id) => {
    const r = state.catalog.rows[id];
    const src = state.catalog.srcFiles[r[fm.srcIdx]];
    const sel = id === state.selectedId ? " selected" : "";
    const excerpt = state.excerpts.get(id);
    return `<button type="button" class="row-item${sel}" data-id="${id}">` +
      `<div class="row-top"><span class="row-name">${esc(r[fm.name])}</span>` +
      `<span class="${gameBadge(r[fm.game])}">${esc(r[fm.game] || "?")}</span></div>` +
      `<div class="row-meta">#${r[fm.logicalId]} · ${r[fm.nMembers]} build${r[fm.nMembers] === 1 ? "" : "s"}` +
      (src ? ` · ${esc(src)}` : "") + `</div>` +
      (excerpt ? `<div class="row-excerpt">${excerpt}</div>` : "") +
      `</button>`;
  }).join("");

  list.querySelectorAll(".row-item").forEach((btn) => {
    btn.addEventListener("click", () => selectFunction(Number(btn.dataset.id)));
  });

  const more = el("show-more");
  more.hidden = slice.length >= total;
  if (!more.hidden) more.textContent = `Show more (${(total - slice.length).toLocaleString()} remaining)`;
}

async function selectFunction(id) {
  const fm = state.fm;
  const r = state.catalog.rows[id];
  if (!r) return;
  state.selectedId = id;
  el("result-list").querySelectorAll(".row-item").forEach((b) => {
    b.classList.toggle("selected", Number(b.dataset.id) === id);
  });

  const src = state.catalog.srcFiles[r[fm.srcIdx]];
  const line = r[fm.srcLine];
  const ghUrl = src
    ? `${state.repo.blobBase}${src.split("/").map(encodeURIComponent).join("/")}${line ? "#L" + line : ""}`
    : "";

  el("viewer-head").innerHTML =
    `<div class="viewer-path"><strong>${esc(r[fm.name])}</strong> <span class="muted">#${r[fm.logicalId]}</span></div>` +
    `<div class="viewer-meta">` +
    `<span class="${gameBadge(r[fm.game])}">${esc(r[fm.game])}</span>` +
    `<span>${r[fm.nMembers]} build${r[fm.nMembers] === 1 ? "" : "s"}</span>` +
    (r[fm.signature] ? `<code>${esc(r[fm.signature])}</code>` : "") +
    (ghUrl ? `<a href="${ghUrl}" target="_blank" rel="noopener">${esc(src)}${line ? ":" + line : ""} ↗</a>` : "") +
    `</div>`;

  renderRelations(id);

  const matrixRows = r[fm.identities].map(([bidx, addr, conf, method]) => {
    const b = state.catalog.binaries[bidx];
    return `<tr><td>${esc(b.game)}</td><td>${esc(b.platform)}</td><td>${esc(b.arch)}/${b.bits}</td><td><code>${esc(b.slug)}</code></td><td><code>${esc(addr)}</code></td><td>${conf}%</td><td>${esc(method)}</td></tr>`;
  }).join("");

  const matrixHtml = `<div class="matrix-wrap"><h3>Cross-Build Identity Matrix (${r[fm.identities].length})</h3>` +
    `<table class="matrix"><thead><tr><th>Game</th><th>Platform</th><th>Arch</th><th>Binary</th><th>VA</th><th>Conf</th><th>Method</th></tr></thead><tbody>${matrixRows}</tbody></table></div>`;

  if (!src) {
    el("viewer-body").innerHTML = matrixHtml + `<div class="empty-state muted">No mapped C++ sourceport marker in <code>docs/fnindex.tsv</code> for this logical function.</div>`;
    return;
  }

  el("viewer-body").innerHTML = matrixHtml + `<div class="empty-state muted">Loading ${esc(src)}…</div>`;
  try {
    const resp = await fetch(`./raw/${src.split("/").map(encodeURIComponent).join("/")}`);
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
    const text = await resp.text();
    if (state.selectedId !== id) return;
    const lines = text.replace(/\r\n/g, "\n").split("\n");
    const start = line ? Math.max(0, line - 35) : 0;
    const end = line ? Math.min(lines.length, line + 165) : Math.min(lines.length, 400);
    const codeRows = [];
    for (let i = start; i < end; i++) {
      const n = i + 1;
      const hl = n === line ? ' class="hl"' : "";
      codeRows.push(`<tr id="L${n}"${hl}><td class="ln">${n}</td><td class="lc">${highlightCppLine(lines[i])}</td></tr>`);
    }
    el("viewer-body").innerHTML = matrixHtml + `<table class="code-table"><tbody>${codeRows.join("")}</tbody></table>`;
    if (line) {
      const tr = document.getElementById(`L${line}`);
      if (tr) tr.scrollIntoView({ block: "center" });
    }
  } catch (err) {
    el("viewer-body").innerHTML = matrixHtml + `<div class="empty-state">Could not load ${esc(src)}: ${esc(err.message)}</div>`;
  }
}

function renderRelations(id) {
  const fm = state.fm;
  const rows = state.catalog.rows;
  const r = rows[id];
  const callees = buildTransitiveTree(rows, fm, id, "callees");
  const callers = buildTransitiveTree(rows, fm, id, "callers");

  const treeHtml = (res) => {
    if (!res.items.length) return `<div class="rel-empty">None</div>`;
    let html = res.items.map(({ id: tid, depth, cycle }) => {
      const tr = rows[tid];
      const indent = "  ".repeat(depth) + (depth ? "└ " : "");
      return `<div class="tree-row"><span class="tree-indent">${indent}</span>` +
        `<button type="button" class="rel-link" data-jump="${tid}">` +
        `<span>${esc(tr[fm.name])}${cycle ? " ↺" : ""}</span>` +
        `<span class="rel-sub">#${tr[fm.logicalId]}</span></button></div>`;
    }).join("");
    if (res.truncated) html += `<div class="rel-empty">…capped</div>`;
    return html;
  };

  const simHtml = r[fm.similar].length
    ? r[fm.similar].map(([tid, pct]) => `<button type="button" class="rel-link" data-jump="${tid}"><span>${esc(rows[tid][fm.name])}</span><span class="sim-pct">${pct}%</span></button>`).join("")
    : `<div class="rel-empty">None</div>`;

  const body = el("rel-body");
  body.innerHTML =
    `<div class="rel-sec"><h3>Calls / Callees (${r[fm.callees].length} direct)</h3>${treeHtml(callees)}</div>` +
    `<div class="rel-sec"><h3>Called by / Callers (${r[fm.callers].length} direct)</h3>${treeHtml(callers)}</div>` +
    `<div class="rel-sec"><h3>Same Class / Similar (${r[fm.similar].length})</h3>${simHtml}</div>`;

  body.querySelectorAll("[data-jump]").forEach((btn) => {
    btn.addEventListener("click", () => selectFunction(Number(btn.dataset.jump)));
  });
}

async function init() {
  const resp = await fetch("./data/catalog.json");
  const catalog = await resp.json();
  state.catalog = catalog;
  state.fm = createFieldMap(catalog.fields);
  state.repo = resolveRepo(catalog);
  el("repo-link").href = state.repo.repoUrl;
  state.searchIndex = buildSearchIndex(catalog, state.fm);

  el("corpus-stats").textContent = `${catalog.rows.length.toLocaleString()} logical fns · ${catalog.binaries.length} builds`;
  populateFilters();

  const input = el("search-input");
  let timer = 0;
  input.addEventListener("input", () => {
    state.query = input.value;
    clearTimeout(timer);
    timer = setTimeout(runSearch, state.mode === "code" ? 120 : 15);
  });
  for (const m of ["lookup", "code"]) {
    el(`mode-${m}`).addEventListener("click", () => {
      state.mode = m;
      el("mode-lookup").classList.toggle("active", m === "lookup");
      el("mode-code").classList.toggle("active", m === "code");
      runSearch();
    });
  }
  el("class-filter").addEventListener("change", (e) => {
    state.classFilter = e.target.value;
    runSearch();
  });
  el("show-more").addEventListener("click", () => {
    state.shown += PAGE_SIZE;
    renderList();
  });
  document.addEventListener("keydown", (e) => {
    if ((e.key === "/" && document.activeElement !== input) || ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k")) {
      e.preventDefault();
      input.focus();
      input.select();
    }
  });
  await runSearch();
}

init().catch((err) => {
  el("corpus-stats").textContent = `Load error: ${err.message}`;
});
