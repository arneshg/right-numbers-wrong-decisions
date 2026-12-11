// A smoke test of demo/index.html without a browser: run the page's own scripts against a minimal stand-in for the
// document, then drive every control for every scenario and fail on any exception or empty panel.
//
//     node demo/test_page.js
//
// It checks that the code runs and that each panel receives content. It does not check layout; that needs a browser.
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

class FakeNode {
  constructor(tag) {
    this.tag = tag;
    this.children = [];
    this.attrs = {};
    this.listeners = {};
    this.style = {};
    this.hidden = false;
    this._text = "";
    this.value = "";
    this.max = "";
  }
  append(...kids) {
    this.children.push(...kids);
  }
  replaceChildren(...kids) {
    this.children = [...kids];
    this._text = "";
  }
  setAttribute(k, v) {
    this.attrs[k] = String(v);
  }
  getAttribute(k) {
    return this.attrs[k];
  }
  addEventListener(type, fn) {
    (this.listeners[type] = this.listeners[type] || []).push(fn);
  }
  fire(type, evt) {
    for (const fn of this.listeners[type] || [])
      fn(Object.assign({ target: this, clientX: 200, clientY: 100, key: "Enter", preventDefault() {} }, evt || {}));
  }
  set textContent(v) {
    this._text = String(v);
    this.children = [];
  }
  get textContent() {
    return this._text + this.children.map((c) => (typeof c === "string" ? c : c.textContent)).join("");
  }
  set className(v) {
    this.attrs.class = v;
  }
  get className() {
    return this.attrs.class || "";
  }
  get offsetWidth() {
    return 120;
  }
  get offsetHeight() {
    return 40;
  }
  getBoundingClientRect() {
    return { left: 0, top: 0, width: 520, height: 250 };
  }
  walk(fn) {
    fn(this);
    for (const c of this.children) if (c instanceof FakeNode) c.walk(fn);
  }
  find(pred) {
    const out = [];
    this.walk((n) => {
      if (pred(n)) out.push(n);
    });
    return out;
  }
}

const html = fs.readFileSync(path.join(__dirname, "index.html"), "utf8");
const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map((m) => m[1]);
const ids = {};
for (const m of html.matchAll(/id="([^"]+)"/g)) ids[m[1]] = new FakeNode("div");
const document = {
  createElement: (t) => new FakeNode(t),
  createElementNS: (_ns, t) => new FakeNode(t),
  getElementById: (id) => {
    if (!ids[id]) throw new Error(`the page has no element with id ${id}`);
    return ids[id];
  },
};
const context = vm.createContext({
  document,
  window: { innerWidth: 1200, innerHeight: 800 },
  console,
  Math,
  JSON,
  Number,
  String,
  Object,
  Array,
  Infinity,
});
vm.runInContext(scripts.join("\n") + "\nthis.__DATA = DATA;", context);
const DATA = context.__DATA;

let checks = 0;
function nonEmpty(id) {
  checks += 1;
  if (!ids[id].hidden && !ids[id].textContent.trim() && !ids[id].children.length)
    throw new Error(`panel ${id} is empty`);
}
function buttons(id) {
  return ids[id].children.filter((c) => c instanceof FakeNode && c.tag === "button");
}

for (let i = 0; i < DATA.scenarios.length; i++) {
  ids.scenario.value = String(i);
  ids.scenario.fire("change");
  for (const v of [0, 1]) {
    buttons("version")[v].fire("click");
    const rows = ids.patients.children.filter((c) => c.attrs && c.attrs.role === "button");
    if (rows.length !== DATA.scenarios[i].patients.length)
      throw new Error(`scenario ${DATA.scenarios[i].id}: ${rows.length} patient rows`);
    for (let p = 0; p < rows.length; p++) {
      ids.patients.children.filter((c) => c.attrs && c.attrs.role === "button")[p].fire(p % 2 ? "keydown" : "click");
      for (const id of [
        "topic",
        "update",
        "provenance",
        "forest",
        "pooled",
        "rule",
        "patients",
        "wrote",
        "wrote-h",
        "reading",
        "chain",
        "chain-note",
      ])
        nonEmpty(id);
      if (ids.wrote.children.length !== 2) throw new Error("two derivations expected");
      for (const b of buttons("compare")) {
        if (!b.attrs.disabled) {
          b.fire("click");
          nonEmpty("wrote");
        }
      }
    }
  }
  if (!ids["sweep-col"].hidden) {
    for (let r = 0; r < buttons("risk").length; r++) {
      buttons("risk")[r].fire("click");
      nonEmpty("sweep");
      nonEmpty("sweep-note");
    }
    for (const hit of ids.sweep.find((n) => n.tag === "rect" && n.listeners.mousemove)) {
      hit.fire("mousemove");
      hit.fire("mouseleave");
    }
  }
  for (const hit of ids.forest.find((n) => n.tag === "rect" && n.listeners.mousemove)) {
    hit.fire("mousemove");
    hit.fire("mouseleave");
  }
}
if (DATA.controlled) {
  for (let sIdx = 0; sIdx < DATA.controlled.series.length; sIdx++) {
    buttons("series")[sIdx].fire("click");
    for (let k = 0; k < DATA.controlled.series[sIdx].items.length; k++) {
      ids.value.value = String(k);
      ids.value.fire("input");
      nonEmpty("ctl");
      nonEmpty("ctl-note");
    }
  }
}
ids.next.fire("click");
for (const id of ["chips", "stats", "by-pos", "cost", "cost-note", "totals-lede", "files"]) nonEmpty(id);
// the one-line note on Part II: shown only when the build gave one, and it points to the paper, not to data
if (DATA.meta.part2) {
  nonEmpty("part-note");
  const note = ids["part-note"].textContent;
  if (ids["part-note"].hidden || !note.includes("Part I") || !note.includes("section 8"))
    throw new Error("the note on Part II is hidden or does not say where Part II is");
} else if (ids["part-note"].textContent.trim()) throw new Error("a note on Part II without Part II");
if (!/id="part-note"[^>]*hidden/.test(html)) throw new Error("the note on Part II must start hidden in the page");
console.log(
  `ok: ${DATA.scenarios.length} scenarios, ${checks} panel checks, controlled ${DATA.controlled ? "present" : "absent"}, summary ${DATA.summary ? "present" : "absent"}`,
);
