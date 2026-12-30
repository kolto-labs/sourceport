export const FALLBACK_REPO = "kolto-labs/sourceport";

export const FACETS = Object.freeze([
  Object.freeze({ value: "", label: "All" }),
  Object.freeze({ value: "SHARED", label: "Shared K1+K2" }),
  Object.freeze({ value: "K1", label: "K1" }),
  Object.freeze({ value: "K2", label: "K2" }),
  Object.freeze({ value: "HAS_SRC", label: "Has C++ src" }),
  Object.freeze({ value: "CROSS", label: "2+ builds" }),
  Object.freeze({ value: "RECOVERED_C", label: "Has Recovered C" }),
  Object.freeze({ value: "K1_SHARED", label: "K1 Shared" }),
]);

export function esc(s) {
  return String(s)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

export function createFieldMap(fields) {
  const map = Object.create(null);
  fields.forEach((name, idx) => {
    map[name] = idx;
  });
  return map;
}

export function decodeIdentity(tuple, binaries = []) {
  const [binaryIdx, addr, conf, method] = tuple;
  return {
    binaryIdx,
    binary: binaryIdx >= 0 ? binaries[binaryIdx] || null : null,
    addr: addr || "",
    conf: conf ?? 0,
    method: method || "",
  };
}

export function decodeRecoveredC(tuple, binaries = []) {
  const [binaryIdx, addr, name, size, convention, sha, status] = tuple;
  return {
    binaryIdx,
    binary: binaryIdx >= 0 ? binaries[binaryIdx] || null : null,
    addr: addr || "",
    name: name || "",
    size: size || 0,
    convention: convention || "",
    sha: sha || "",
    status: status || "",
  };
}

export function decodeK1Shared(tuple, srcFiles = []) {
  if (!tuple || !tuple.length) return null;
  const [elfAddr, targetAddr, srcIdx, cRepCount, pkgCCount] = tuple;
  return {
    elfAddr: elfAddr || "",
    targetAddr: targetAddr || "",
    srcIdx: srcIdx ?? 0,
    src: srcFiles[srcIdx] || "",
    cRepCount: cRepCount ?? 0,
    pkgCCount: pkgCCount ?? 0,
  };
}

export function decodeTransfer(tuple) {
  const [targetPackage, addr, verdict, basis, sha] = tuple;
  return {
    targetPackage: targetPackage || "",
    addr: addr || "",
    verdict: verdict || "",
    basis: basis || "",
    sha: sha || "",
  };
}

export function decodeConvention(tuple, binaries = []) {
  const [binaryIdx, addr, decoClass, stackBytes, fastcallN, classSource, nSource] = tuple;
  return {
    binaryIdx,
    binary: binaryIdx >= 0 ? binaries[binaryIdx] || null : null,
    addr: addr || "",
    decoClass: decoClass || "",
    stackBytes: stackBytes === undefined ? null : stackBytes,
    fastcallN: fastcallN === undefined ? null : fastcallN,
    classSource: classSource || "",
    nSource: nSource || "",
  };
}

export function decodeSimilar(tuple, rows = null, fm = null) {
  const [id, pct] = tuple;
  const target = rows ? rows[id] : null;
  return {
    id,
    pct: pct ?? 0,
    name: target && fm ? target[fm.name] : "",
    logicalId: target && fm ? target[fm.logicalId] : null,
  };
}

export function decodeRowSummary(catalog, fm, id) {
  const r = catalog.rows[id];
  if (!r) return null;
  return {
    id,
    logicalId: r[fm.logicalId],
    game: r[fm.game] || "",
    name: r[fm.name] || "",
    nMembers: r[fm.nMembers] ?? 0,
    src: catalog.srcFiles[r[fm.srcIdx]] || "",
  };
}

export function resolveRepo(catalog, loc = globalThis.location) {
  const branch = catalog.branch || "main";
  let slug = catalog.repo || "";
  if (!slug && loc) {
    const hostMatch = /^([^.]+)\.github\.io$/i.exec(loc.hostname || "");
    const repoSeg = (loc.pathname || "").split("/").filter(Boolean)[0];
    if (hostMatch && repoSeg) {
      slug = `${hostMatch[1]}/${repoSeg}`;
    }
  }
  if (!slug) slug = FALLBACK_REPO;
  const blobBase = `https://github.com/${slug}/blob/${encodeURIComponent(branch)}/`;
  return {
    slug,
    branch,
    repoUrl: `https://github.com/${slug}`,
    blobBase,
    docsUrl: `${blobBase}docs/kotorxid/README.md`,
  };
}

export function buildGithubBlobUrl(repoInfo, srcPath, line = 0) {
  if (!repoInfo || !repoInfo.blobBase || !srcPath) return "";
  const encodedPath = String(srcPath).split("/").map(encodeURIComponent).join("/");
  return `${repoInfo.blobBase}${encodedPath}${line ? `#L${line}` : ""}`;
}

export function sliceSourceWindow(text, centerLine = 0, radius = 100) {
  const lines = String(text ?? "").replace(/\r\n/g, "\n").split("\n");
  const line = Number(centerLine) || 0;
  const r = Math.max(0, Number(radius) || 0);
  const start = line > 0 ? Math.max(0, line - 1 - r) : 0;
  const end = line > 0 ? Math.min(lines.length, line - 1 + r + 1) : Math.min(lines.length, r * 2);
  const windowLines = [];
  for (let i = start; i < end; i++) {
    const lineNumber = i + 1;
    windowLines.push({
      lineNumber,
      text: lines[i],
      highlight: line > 0 && lineNumber === line,
    });
  }
  return {
    lines: windowLines,
    startLine: start + 1,
    endLine: end,
    totalLines: lines.length,
  };
}

export function buildSearchIndex(catalog, fm) {
  return catalog.rows.map((r) => {
    const cls = catalog.classes[r[fm.clsIdx]] || "";
    const src = catalog.srcFiles[r[fm.srcIdx]] || "";
    const addrs = r[fm.identities].map((x) => decodeIdentity(x, catalog.binaries).addr).join(" ");
    return `#${r[fm.logicalId]} ${r[fm.name]} ${cls} ${r[fm.mangled]} ${r[fm.signature]} ${src} ${addrs}`.toLowerCase();
  });
}

export function matchesFacets(row, catalog, fm, opts) {
  if (opts.gameFilter === "HAS_SRC") {
    if (!row[fm.srcIdx]) return false;
  } else if (opts.gameFilter === "CROSS") {
    if (row[fm.nMembers] < 2) return false;
  } else if (opts.gameFilter === "RECOVERED_C") {
    const rec = fm.recoveredC !== undefined ? row[fm.recoveredC] : null;
    if (!rec || !rec.length) return false;
  } else if (opts.gameFilter === "K1_SHARED") {
    const k1s = fm.k1Shared !== undefined ? row[fm.k1Shared] : null;
    if (!k1s || !k1s.length) return false;
  } else if (opts.gameFilter && row[fm.game] !== opts.gameFilter) {
    return false;
  }
  if (opts.classFilter && catalog.classes[row[fm.clsIdx]] !== opts.classFilter) {
    return false;
  }
  return true;
}

export function quickSearch(catalog, searchIndex, fm, opts) {
  const terms = (opts.query || "").trim().toLowerCase().split(/\s+/).filter(Boolean);
  const out = [];
  for (let i = 0; i < catalog.rows.length; i++) {
    const row = catalog.rows[i];
    if (!matchesFacets(row, catalog, fm, opts)) continue;
    if (terms.length) {
      const hay = searchIndex[i];
      let ok = true;
      for (const term of terms) {
        if (!hay.includes(term)) {
          ok = false;
          break;
        }
      }
      if (!ok) continue;
    }
    out.push(i);
  }
  return out;
}

export function buildTransitiveTree(rows, fm, rootId, edgeField, maxNodes = 120) {
  const out = [];
  const visited = new Set([rootId]);
  let truncated = false;
  const edgeIdx = fm[edgeField];

  function dfs(id, depth) {
    const kids = rows[id][edgeIdx] || [];
    for (const kid of kids) {
      if (out.length >= maxNodes) {
        truncated = true;
        return;
      }
      const cycle = visited.has(kid);
      out.push({ id: kid, depth, cycle });
      if (!cycle) {
        visited.add(kid);
        if (depth < 5) dfs(kid, depth + 1);
      }
    }
  }
  dfs(rootId, 0);
  return { items: out, truncated };
}

export function buildDetailViewModel(catalog, fm, idx) {
  const r = catalog.rows[idx];
  if (!r) return null;
  const binaries = catalog.binaries || [];
  const srcFiles = catalog.srcFiles || [];
  const classes = catalog.classes || [];
  const src = srcFiles[r[fm.srcIdx]] || "";
  const srcLine = r[fm.srcLine] || 0;
  const rawIdentities = r[fm.identities] || [];
  const rawRec = (fm.recoveredC !== undefined && r[fm.recoveredC]) || [];
  const rawK1S = (fm.k1Shared !== undefined && r[fm.k1Shared]) || [];
  const rawTr = (fm.transfers !== undefined && r[fm.transfers]) || [];
  const rawConv = (fm.conventions !== undefined && r[fm.conventions]) || [];
  const rawSimilar = r[fm.similar] || [];
  const rawCallees = r[fm.callees] || [];
  const rawCallers = r[fm.callers] || [];

  const k1Shared = decodeK1Shared(rawK1S, srcFiles);
  const recoveredC = rawRec.map((t) => decodeRecoveredC(t, binaries));
  const transfers = rawTr.map((t) => decodeTransfer(t));
  const conventions = rawConv.map((t) => decodeConvention(t, binaries));

  const enrichTree = (tree) => ({
    truncated: tree.truncated,
    items: tree.items.map((item) => {
      const target = catalog.rows[item.id];
      return {
        id: item.id,
        depth: item.depth,
        cycle: item.cycle,
        name: target ? target[fm.name] : "",
        logicalId: target ? target[fm.logicalId] : null,
      };
    }),
  });

  return {
    id: idx,
    header: {
      id: idx,
      logicalId: r[fm.logicalId],
      name: r[fm.name] || "",
      game: r[fm.game] || "",
      className: classes[r[fm.clsIdx]] || "",
      signature: r[fm.signature] || "",
      mangled: r[fm.mangled] || "",
      nMembers: r[fm.nMembers] ?? 0,
      src,
      srcLine,
    },
    badges: {
      game: r[fm.game] || "",
      hasRecoveredC: recoveredC.length > 0,
      hasK1Shared: Boolean(k1Shared),
    },
    identities: rawIdentities.map((t) => decodeIdentity(t, binaries)),
    warehouse: {
      hasAny: Boolean(k1Shared || recoveredC.length || transfers.length || conventions.length),
      k1Shared,
      recoveredC,
      transfers,
      conventions,
    },
    callees: {
      directCount: rawCallees.length,
      tree: enrichTree(buildTransitiveTree(catalog.rows, fm, idx, "callees")),
    },
    callers: {
      directCount: rawCallers.length,
      tree: enrichTree(buildTransitiveTree(catalog.rows, fm, idx, "callers")),
    },
    similar: rawSimilar.map((t) => decodeSimilar(t, catalog.rows, fm)),
    source: {
      path: src,
      line: srcLine,
    },
  };
}

const CPP_RE = /\/\/[^\r\n]*|\/\*[\s\S]*?\*\/|"(?:\\.|[^"\\])*"|\b(?:void|bool|char|short|int|long|float|double|unsigned|signed|size_t|uint8_t|uint16_t|uint32_t|uint64_t|int32_t|int64_t|auto|const|static|inline|virtual|override|struct|class|enum|namespace|typedef|using|nullptr|true|false)\b|\b(?:if|else|switch|case|default|while|for|do|break|continue|return|goto|new|delete|this|public|private|protected)\b|\b0x[0-9a-fA-F]+\b|\b\d+(?:\.\d+)?f?\b|^\s*#\s*(?:include|if|ifdef|ifndef|elif|else|endif|define|pragma)[^\r\n]*/gm;
const CPP_KW = new Set(["if","else","switch","case","default","while","for","do","break","continue","return","goto","new","delete","this","public","private","protected"]);
const CPP_TY = new Set(["void","bool","char","short","int","long","float","double","unsigned","signed","size_t","uint8_t","uint16_t","uint32_t","uint64_t","int32_t","int64_t","auto","const","static","inline","virtual","override","struct","class","enum","namespace","typedef","using","nullptr","true","false"]);

export function highlightCppLine(raw) {
  let out = "";
  let last = 0;
  CPP_RE.lastIndex = 0;
  let m;
  while ((m = CPP_RE.exec(raw)) !== null) {
    if (m.index > last) out += esc(raw.slice(last, m.index));
    const tok = m[0];
    if (tok.startsWith("//") || tok.startsWith("/*")) {
      out += `<span class="tok-com">${esc(tok)}</span>`;
    } else if (tok.startsWith('"')) {
      out += `<span class="tok-str">${esc(tok)}</span>`;
    } else if (/^\s*#/.test(tok)) {
      out += `<span class="tok-pp">${esc(tok)}</span>`;
    } else if (CPP_KW.has(tok)) {
      out += `<span class="tok-kw">${esc(tok)}</span>`;
    } else if (CPP_TY.has(tok)) {
      out += `<span class="tok-ty">${esc(tok)}</span>`;
    } else {
      out += `<span class="tok-num">${esc(tok)}</span>`;
    }
    last = CPP_RE.lastIndex;
  }
  if (last < raw.length) out += esc(raw.slice(last));
  return out;
}
