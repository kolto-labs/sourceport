import test from "node:test";
import assert from "node:assert/strict";
import {
  buildSearchIndex,
  buildTransitiveTree,
  createFieldMap,
  highlightCppLine,
  quickSearch,
  resolveRepo,
} from "./catalog_engine.js";

test("createFieldMap decodes permuted fields cleanly", () => {
  const fields = ["name", "logicalId", "id", "game", "clsIdx", "signature", "srcIdx", "srcLine", "mangled", "nMembers", "identities", "callees", "callers", "similar", "recoveredC", "k1Shared", "transfers", "conventions"];
  const fm = createFieldMap(fields);
  const catalog = {
    repo: "",
    branch: "main",
    classes: ["", "CExoApp"],
    srcFiles: ["", "src/app.cpp"],
    rows: [
      ["CExoApp::GetBuf", 100, 0, "SHARED", 1, "void* GetBuf()", 1, 10, "_ZN7CExoApp6GetBufEv", 2, [[0, "0x2e8df8", 100, "name"]], [1], [], [], [[0, "0x2e8df8", "CExoApp::GetBuf", 48, "__thiscall", "abcdef012345", "ok"]], ["0x1e8df8", "0x2e8df8", 1, 1, 0], [], []],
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
