import test from "node:test";
import assert from "node:assert/strict";
import {
  FACETS,
  buildDetailViewModel,
  buildGithubBlobUrl,
  buildSearchIndex,
  buildTransitiveTree,
  createFieldMap,
  decodeConvention,
  decodeIdentity,
  decodeK1Shared,
  decodeRecoveredC,
  decodeSimilar,
  decodeTransfer,
  highlightCppLine,
  quickSearch,
  resolveRepo,
  sliceSourceWindow,
} from "./catalog_engine.js";

test("FACETS exposes the 8 filter chips with labels matching index.html", () => {
  assert.deepEqual(
    FACETS.map((f) => [f.value, f.label]),
    [
      ["", "All"],
      ["SHARED", "Shared K1+K2"],
      ["K1", "K1"],
      ["K2", "K2"],
      ["HAS_SRC", "Has C++ src"],
      ["CROSS", "2+ builds"],
      ["RECOVERED_C", "Has Recovered C"],
      ["K1_SHARED", "K1 Shared"],
    ],
  );
});

test("decoders unpack all 6 nested tuple shapes cleanly", () => {
  const binaries = [
    { id: 2, slug: "K1__android", game: "K1", platform: "android", arch: "AARCH64", bits: 64 },
    { id: 13, slug: "TSL__android", game: "K2", platform: "android", arch: "AARCH64", bits: 64 },
  ];
  const srcFiles = ["", "src/app.cpp"];

  assert.deepEqual(decodeIdentity([0, "0x2e8df8", 100, "name"], binaries), {
    binaryIdx: 0,
    binary: binaries[0],
    addr: "0x2e8df8",
    conf: 100,
    method: "name",
  });

  assert.deepEqual(
    decodeRecoveredC([0, "0x2e8df8", "CExoApp::GetBuf", 48, "__thiscall", "abcdef012345", "ok"], binaries),
    {
      binaryIdx: 0,
      binary: binaries[0],
      addr: "0x2e8df8",
      name: "CExoApp::GetBuf",
      size: 48,
      convention: "__thiscall",
      sha: "abcdef012345",
      status: "ok",
    },
  );

  assert.equal(decodeK1Shared([], srcFiles), null);
  assert.deepEqual(decodeK1Shared(["0x1e8df8", "0x2e8df8", 1, 2, 1], srcFiles), {
    elfAddr: "0x1e8df8",
    targetAddr: "0x2e8df8",
    srcIdx: 1,
    src: "src/app.cpp",
    cRepCount: 2,
    pkgCCount: 1,
  });

  assert.deepEqual(
    decodeTransfer(["K1__win", "0x401060", "exact_unit_slice", "pair-data", "deadbeef0011"]),
    {
      targetPackage: "K1__win",
      addr: "0x401060",
      verdict: "exact_unit_slice",
      basis: "pair-data",
      sha: "deadbeef0011",
    },
  );

  assert.deepEqual(
    decodeConvention([1, "0x00601A14", "ecx", 4, 12, "same_game", "ret_imm"], binaries),
    {
      binaryIdx: 1,
      binary: binaries[1],
      addr: "0x00601A14",
      decoClass: "ecx",
      stackBytes: 4,
      fastcallN: 12,
      classSource: "same_game",
      nSource: "ret_imm",
    },
  );

  const nullConv = decodeConvention([1, "0x00601A20", "std", null, undefined, "inferred", ""], binaries);
  assert.equal(nullConv.stackBytes, null);
  assert.equal(nullConv.fastcallN, null);

  assert.deepEqual(decodeSimilar([1, 88]), {
    id: 1,
    pct: 88,
    name: "",
    logicalId: null,
  });
});

test("createFieldMap decodes permuted fields cleanly", () => {
  const fields = ["name", "logicalId", "id", "game", "clsIdx", "signature", "srcIdx", "srcLine", "mangled", "nMembers", "identities", "callees", "callers", "similar", "recoveredC", "k1Shared", "transfers", "conventions"];
  const fm = createFieldMap(fields);
  const catalog = {
    repo: "",
    branch: "main",
    binaries: [{ id: 2, slug: "K1__android", game: "K1", platform: "android", arch: "AARCH64", bits: 64 }],
    classes: ["", "CExoApp"],
    srcFiles: ["", "src/app.cpp"],
    rows: [
      ["CExoApp::GetBuf", 100, 0, "SHARED", 1, "void* GetBuf()", 1, 10, "_ZN7CExoApp6GetBufEv", 2, [[0, "0x2e8df8", 100, "name"]], [1], [], [[1, 85]], [[0, "0x2e8df8", "CExoApp::GetBuf", 48, "__thiscall", "abcdef012345", "ok"]], ["0x1e8df8", "0x2e8df8", 1, 1, 0], [["K1__win", "0x401060", "exact_unit_slice", "pair-data", "deadbeef0011"]], [[0, "0x2e8df8", "ecx", 4, 0, "same_game", "ret_imm"]]],
      ["CExoApp::GetSize", 101, 1, "K2", 1, "int GetSize()", 0, 0, "", 1, [[0, "0x2e8e00", 95, "name"]], [0], [0], [], [], [], [], []],
    ],
  };
  const idx = buildSearchIndex(catalog, fm);
  assert.deepEqual(quickSearch(catalog, idx, fm, { query: "0x2e8df8", gameFilter: "", classFilter: "" }), [0]);
  assert.deepEqual(quickSearch(catalog, idx, fm, { query: "", gameFilter: "HAS_SRC", classFilter: "" }), [0]);
  assert.deepEqual(quickSearch(catalog, idx, fm, { query: "", gameFilter: "CROSS", classFilter: "CExoApp" }), [0]);
  assert.deepEqual(quickSearch(catalog, idx, fm, { query: "", gameFilter: "RECOVERED_C", classFilter: "" }), [0]);
  assert.deepEqual(quickSearch(catalog, idx, fm, { query: "", gameFilter: "K1_SHARED", classFilter: "" }), [0]);

  const tree = buildTransitiveTree(catalog.rows, fm, 0, "callees");
  assert.equal(tree.items.length, 2);
  assert.equal(tree.items[1].cycle, true);

  const vm = buildDetailViewModel(catalog, fm, 0);
  assert.equal(vm.header.logicalId, 100);
  assert.equal(vm.header.className, "CExoApp");
  assert.equal(vm.badges.hasRecoveredC, true);
  assert.equal(vm.badges.hasK1Shared, true);
  assert.equal(vm.identities[0].addr, "0x2e8df8");
  assert.equal(vm.warehouse.hasAny, true);
  assert.equal(vm.warehouse.k1Shared.src, "src/app.cpp");
  assert.equal(vm.warehouse.recoveredC[0].sha, "abcdef012345");
  assert.equal(vm.warehouse.transfers[0].verdict, "exact_unit_slice");
  assert.equal(vm.warehouse.conventions[0].decoClass, "ecx");
  assert.equal(vm.callees.directCount, 1);
  assert.equal(vm.callees.tree.items[0].name, "CExoApp::GetSize");
  assert.equal(vm.similar[0].name, "CExoApp::GetSize");
  assert.equal(vm.similar[0].pct, 85);
  assert.deepEqual(vm.source, { path: "src/app.cpp", line: 10 });

  const vmEmpty = buildDetailViewModel(catalog, fm, 1);
  assert.equal(vmEmpty.badges.hasRecoveredC, false);
  assert.equal(vmEmpty.badges.hasK1Shared, false);
  assert.equal(vmEmpty.warehouse.hasAny, false);
  assert.equal(vmEmpty.source.path, "");
  assert.equal(buildDetailViewModel(catalog, fm, 999), null);
});

test("sliceSourceWindow centers on target line and handles CRLF and zero line", () => {
  const text = Array.from({ length: 10 }, (_, i) => `line ${i + 1}`).join("\r\n");
  const centered = sliceSourceWindow(text, 5, 2);
  assert.equal(centered.startLine, 3);
  assert.equal(centered.endLine, 7);
  assert.equal(centered.totalLines, 10);
  assert.equal(centered.lines.length, 5);
  assert.deepEqual(centered.lines[2], { lineNumber: 5, text: "line 5", highlight: true });
  assert.equal(centered.lines[0].highlight, false);

  const clamped = sliceSourceWindow(text, 1, 2);
  assert.equal(clamped.startLine, 1);
  assert.equal(clamped.endLine, 3);

  const head = sliceSourceWindow(text, 0, 2);
  assert.equal(head.startLine, 1);
  assert.equal(head.endLine, 4);
  assert.equal(head.lines.every((l) => !l.highlight), true);
});

test("buildGithubBlobUrl encodes segments and appends line anchor", () => {
  const repo = resolveRepo({ repo: "me/sourceport", branch: "dev" });
  assert.equal(
    buildGithubBlobUrl(repo, "src/dir name/app.cpp", 42),
    "https://github.com/me/sourceport/blob/dev/src/dir%20name/app.cpp#L42",
  );
  assert.equal(
    buildGithubBlobUrl(repo, "src/app.cpp", 0),
    "https://github.com/me/sourceport/blob/dev/src/app.cpp",
  );
  assert.equal(buildGithubBlobUrl(repo, "", 10), "");
  assert.equal(buildGithubBlobUrl(null, "src/app.cpp", 10), "");
});

test("resolveRepo supports catalog, github.io fork, fallback, and docsUrl", () => {
  const custom = resolveRepo({ repo: "me/sourceport", branch: "dev" });
  assert.equal(custom.slug, "me/sourceport");
  assert.equal(custom.docsUrl, "https://github.com/me/sourceport/blob/dev/docs/kotorxid/README.md");
  const fork = resolveRepo({ repo: "", branch: "main" }, { hostname: "alice.github.io", pathname: "/sourceport/" });
  assert.equal(fork.slug, "alice/sourceport");
  assert.equal(fork.docsUrl, "https://github.com/alice/sourceport/blob/main/docs/kotorxid/README.md");
  assert.equal(resolveRepo({ repo: "" }, { hostname: "localhost", pathname: "/" }).slug, "kolto-labs/sourceport");
});

test("highlightCppLine marks keywords and comments", () => {
  const html = highlightCppLine("return 0x10; // ok");
  assert.match(html, /tok-kw/);
  assert.match(html, /tok-num/);
  assert.match(html, /tok-com/);
});
