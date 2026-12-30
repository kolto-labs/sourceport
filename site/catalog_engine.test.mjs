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
  const fields = ["name", "logicalId", "id", "game", "clsIdx", "signature", "srcIdx", "srcLine", "mangled", "nMembers", "identities", "callees", "callers", "similar"];
  const fm = createFieldMap(fields);
  const catalog = {
    repo: "",
    branch: "main",
    classes: ["", "CExoApp"],
    srcFiles: ["", "src/app.cpp"],
    rows: [
      ["CExoApp::GetBuf", 100, 0, "SHARED", 1, "void* GetBuf()", 1, 10, "_ZN7CExoApp6GetBufEv", 2, [[0, "0x2e8df8", 100, "name"]], [1], [], []],
      ["CExoApp::GetSize", 101, 1, "K2", 1, "int GetSize()", 0, 0, "", 1, [[0, "0x2e8e00", 95, "name"]], [0], [0], []],
    ],
  };
  const idx = buildSearchIndex(catalog, fm);
  assert.deepEqual(quickSearch(catalog, idx, fm, { query: "0x2e8df8", gameFilter: "", classFilter: "" }), [0]);
  assert.deepEqual(quickSearch(catalog, idx, fm, { query: "", gameFilter: "HAS_SRC", classFilter: "" }), [0]);
  assert.deepEqual(quickSearch(catalog, idx, fm, { query: "", gameFilter: "CROSS", classFilter: "CExoApp" }), [0]);

  const tree = buildTransitiveTree(catalog.rows, fm, 0, "callees");
  assert.equal(tree.items.length, 2);
  assert.equal(tree.items[1].cycle, true);
});

test("resolveRepo supports catalog, github.io fork, and fallback", () => {
  assert.equal(resolveRepo({ repo: "me/sourceport", branch: "dev" }).slug, "me/sourceport");
  assert.equal(
    resolveRepo({ repo: "", branch: "main" }, { hostname: "alice.github.io", pathname: "/sourceport/" }).slug,
    "alice/sourceport",
  );
  assert.equal(resolveRepo({ repo: "" }, { hostname: "localhost", pathname: "/" }).slug, "kolto-labs/sourceport");
});

test("highlightCppLine marks keywords and comments", () => {
  const html = highlightCppLine("return 0x10; // ok");
  assert.match(html, /tok-kw/);
  assert.match(html, /tok-num/);
  assert.match(html, /tok-com/);
});
