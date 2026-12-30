export const FALLBACK_REPO = "kolto-labs/sourceport";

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

export function buildSearchIndex(catalog, fm) {
  return catalog.rows.map((r) => {
    const cls = catalog.classes[r[fm.clsIdx]] || "";
    const src = catalog.srcFiles[r[fm.srcIdx]] || "";
    const addrs = r[fm.identities].map((x) => x[1]).join(" ");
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
