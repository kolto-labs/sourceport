import {
  FACETS,
  buildDetailViewModel,
  buildGithubBlobUrl,
  buildSearchIndex,
  createFieldMap,
  decodeRowSummary,
  esc,
  highlightCppLine,
  quickSearch,
  resolveRepo,
  sliceSourceWindow,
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
  pills.innerHTML = FACETS
    .map(({ value, label }) => `<button type="button" class="pill${state.gameFilter === value ? " active" : ""}" data-g="${esc(value)}">${esc(label)}</button>`)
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
      if (Number.isInteger(id) && id >= 0 && decodeRowSummary(state.catalog, state.fm, id)) {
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
  const total = state.matches.length;
  el("result-count").textContent = `${total.toLocaleString()} function${total === 1 ? "" : "s"}`;
  const slice = state.matches.slice(0, state.shown);
  list.innerHTML = slice.map((id) => {
    const row = decodeRowSummary(state.catalog, state.fm, id);
    const sel = id === state.selectedId ? " selected" : "";
    const excerpt = state.excerpts.get(id);
    return `<button type="button" class="row-item${sel}" data-id="${id}">` +
      `<div class="row-top"><span class="row-name">${esc(row.name)}</span>` +
      `<span class="${gameBadge(row.game)}">${esc(row.game || "?")}</span></div>` +
      `<div class="row-meta">#${row.logicalId} · ${row.nMembers} build${row.nMembers === 1 ? "" : "s"}` +
      (row.src ? ` · ${esc(row.src)}` : "") + `</div>` +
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

function renderWarehouseSection(wh) {
  if (!wh.hasAny) return "";
  const parts = [];
  if (wh.k1Shared) {
    const k = wh.k1Shared;
    parts.push(
      `<div class="wh-sub">K1 Shared Target</div>` +
      `<div class="wh-kv">` +
      `<span>ELF <code>${esc(k.elfAddr)}</code></span>` +
      `<span>Warehouse <code>${esc(k.targetAddr)}</code></span>` +
      (k.src ? `<span>Site <code>${esc(k.src)}</code></span>` : "") +
      `<span>C reps: ${k.cRepCount}</span>` +
      `<span>Pkg C: ${k.pkgCCount}</span>` +
      `</div>`,
    );
  }
  if (wh.recoveredC.length) {
    const recRows = wh.recoveredC.map((rec) =>
      `<tr><td><code>${esc(rec.binary ? rec.binary.slug : "")}</code></td><td><code>${esc(rec.addr || "-")}</code></td><td><code>${esc(rec.name)}</code></td><td>${rec.size || "-"}</td><td>${esc(rec.convention || "-")}</td><td><code>${esc(rec.sha || "-")}</code></td><td>${esc(rec.status)}</td></tr>`,
    ).join("");
    parts.push(
      `<div class="wh-sub">Canonical Recovered C (${wh.recoveredC.length})</div>` +
      `<table class="matrix"><thead><tr><th>Binary</th><th>VA</th><th>Name</th><th>Size</th><th>Conv</th><th>SHA256</th><th>Status</th></tr></thead><tbody>${recRows}</tbody></table>`,
    );
  }
  if (wh.transfers.length) {
    const trRows = wh.transfers.map((tr) =>
      `<tr><td><code>${esc(tr.targetPackage)}</code></td><td><code>${esc(tr.addr)}</code></td><td>${esc(tr.verdict)}</td><td>${esc(tr.basis)}</td><td><code>${esc(tr.sha || "-")}</code></td></tr>`,
    ).join("");
    parts.push(
      `<div class="wh-sub">Windows Transfer Receipts (${wh.transfers.length})</div>` +
      `<table class="matrix"><thead><tr><th>Target Package</th><th>VA</th><th>Verdict</th><th>Basis</th><th>SHA256</th></tr></thead><tbody>${trRows}</tbody></table>`,
    );
  }
  if (wh.conventions.length) {
    const convRows = wh.conventions.map((c) => {
      const sb = c.stackBytes === null ? "-" : c.stackBytes;
      const fn = c.fastcallN === null ? "-" : c.fastcallN;
      return `<tr><td><code>${esc(c.binary ? c.binary.slug : "")}</code></td><td><code>${esc(c.addr)}</code></td><td><code>${esc(c.decoClass)}</code></td><td>${sb}</td><td>${fn}</td><td>${esc(c.classSource)} / ${esc(c.nSource)}</td></tr>`;
    }).join("");
    parts.push(
      `<div class="wh-sub">Derived Calling Conventions (${wh.conventions.length})</div>` +
      `<table class="matrix"><thead><tr><th>Binary</th><th>VA</th><th>Class</th><th>Stack</th><th>Fastcall N</th><th>Source</th></tr></thead><tbody>${convRows}</tbody></table>`,
    );
  }
  return `<div class="matrix-wrap"><h3>Warehouse Recovery &amp; Calling Convention</h3>${parts.join("")}</div>`;
}

function renderRelations(vm) {
  const treeHtml = (tree) => {
    if (!tree.items.length) return `<div class="rel-empty">None</div>`;
    let html = tree.items.map((item) => {
      const indent = "  ".repeat(item.depth) + (item.depth ? "└ " : "");
      return `<div class="tree-row"><span class="tree-indent">${indent}</span>` +
        `<button type="button" class="rel-link" data-jump="${item.id}">` +
        `<span>${esc(item.name)}${item.cycle ? " ↺" : ""}</span>` +
        `<span class="rel-sub">#${item.logicalId}</span></button></div>`;
    }).join("");
    if (tree.truncated) html += `<div class="rel-empty">…capped</div>`;
    return html;
  };

  const simHtml = vm.similar.length
    ? vm.similar.map((s) => `<button type="button" class="rel-link" data-jump="${s.id}"><span>${esc(s.name)}</span><span class="sim-pct">${s.pct}%</span></button>`).join("")
    : `<div class="rel-empty">None</div>`;

  const body = el("rel-body");
  body.innerHTML =
    `<div class="rel-sec"><h3>Calls / Callees (${vm.callees.directCount} direct)</h3>${treeHtml(vm.callees.tree)}</div>` +
    `<div class="rel-sec"><h3>Called by / Callers (${vm.callers.directCount} direct)</h3>${treeHtml(vm.callers.tree)}</div>` +
    `<div class="rel-sec"><h3>Same Class / Similar (${vm.similar.length})</h3>${simHtml}</div>`;

  body.querySelectorAll("[data-jump]").forEach((btn) => {
    btn.addEventListener("click", () => selectFunction(Number(btn.dataset.jump)));
  });
}

async function selectFunction(id) {
  const vm = buildDetailViewModel(state.catalog, state.fm, id);
  if (!vm) return;
  state.selectedId = id;
  el("result-list").querySelectorAll(".row-item").forEach((b) => {
    b.classList.toggle("selected", Number(b.dataset.id) === id);
  });

  const { header, badges, source } = vm;
  const ghUrl = buildGithubBlobUrl(state.repo, source.path, source.line);

  el("viewer-head").innerHTML =
    `<div class="viewer-path"><strong>${esc(header.name)}</strong> <span class="muted">#${header.logicalId}</span></div>` +
    `<div class="viewer-meta">` +
    `<span class="${gameBadge(badges.game)}">${esc(badges.game)}</span>` +
    (badges.hasRecoveredC ? `<span class="badge badge-rec">Recovered C</span>` : "") +
    (badges.hasK1Shared ? `<span class="badge badge-k1s">K1 Shared</span>` : "") +
    `<span>${header.nMembers} build${header.nMembers === 1 ? "" : "s"}</span>` +
    (header.signature ? `<code>${esc(header.signature)}</code>` : "") +
    (ghUrl ? `<a href="${ghUrl}" target="_blank" rel="noopener">${esc(source.path)}${source.line ? ":" + source.line : ""} ↗</a>` : "") +
    `</div>`;

  renderRelations(vm);

  const matrixRows = vm.identities.map((ident) => {
    const b = ident.binary;
    return `<tr><td>${esc(b.game)}</td><td>${esc(b.platform)}</td><td>${esc(b.arch)}/${b.bits}</td><td><code>${esc(b.slug)}</code></td><td><code>${esc(ident.addr)}</code></td><td>${ident.conf}%</td><td>${esc(ident.method)}</td></tr>`;
  }).join("");

  const topHtml =
    `<div class="matrix-wrap"><h3>Cross-Build Identity Matrix (${vm.identities.length})</h3>` +
    `<table class="matrix"><thead><tr><th>Game</th><th>Platform</th><th>Arch</th><th>Binary</th><th>VA</th><th>Conf</th><th>Method</th></tr></thead><tbody>${matrixRows}</tbody></table></div>` +
    renderWarehouseSection(vm.warehouse);

  if (!source.path) {
    el("viewer-body").innerHTML = topHtml + `<div class="empty-state muted">No mapped C++ sourceport marker in <code>docs/fnindex.tsv</code> for this logical function.</div>`;
    return;
  }

  el("viewer-body").innerHTML = topHtml + `<div class="empty-state muted">Loading ${esc(source.path)}…</div>`;
  try {
    const resp = await fetch(`./raw/${source.path.split("/").map(encodeURIComponent).join("/")}`);
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
    const text = await resp.text();
    if (state.selectedId !== id) return;
    const win = sliceSourceWindow(text, source.line, 100);
    const codeRows = win.lines.map((ln) =>
      `<tr id="L${ln.lineNumber}"${ln.highlight ? ' class="hl"' : ""}><td class="ln">${ln.lineNumber}</td><td class="lc">${highlightCppLine(ln.text)}</td></tr>`,
    );
    el("viewer-body").innerHTML = topHtml + `<table class="code-table"><tbody>${codeRows.join("")}</tbody></table>`;
    if (source.line) {
      const tr = document.getElementById(`L${source.line}`);
      if (tr) tr.scrollIntoView({ block: "center" });
    }
  } catch (err) {
    el("viewer-body").innerHTML = topHtml + `<div class="empty-state">Could not load ${esc(source.path)}: ${esc(err.message)}</div>`;
  }
}

async function init() {
  const resp = await fetch("./data/catalog.json");
  const catalog = await resp.json();
  state.catalog = catalog;
  state.fm = createFieldMap(catalog.fields);
  state.repo = resolveRepo(catalog);
  el("repo-link").href = state.repo.repoUrl;
  const docsLink = el("docs-link");
  if (docsLink) docsLink.href = state.repo.docsUrl;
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
