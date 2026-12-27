// Run with: node --test tests/drill_queue.test.mjs
import assert from "node:assert/strict";
import { afterEach, beforeEach, mock, test } from "node:test";
import { DrillPanel } from "../static/drill-panel.js";

const P1 = { priority: "P1_LIFE_THREAT", people_count: 3 };

// Just enough of a page: each part is made the first time the panel looks for it.
function fakeRoot() {
  const parts = {};
  return {
    hidden: false,
    querySelector: (selector) => (parts[selector] ??= {
      textContent: "",
      addEventListener() {},
      replaceChildren() {},
    }),
  };
}

let root, sent, answer;
beforeEach(() => {
  mock.timers.enable({ apis: ["setInterval"] });
  const store = new Map();
  globalThis.sessionStorage = { getItem: (key) => store.get(key) ?? null, setItem: (key, value) => store.set(key, value) };
  sent = [];
  mock.method(globalThis, "fetch", async (_, init) => {
    if (init) sent.push(JSON.parse(init.body));
    return { ok: true, status: 201, json: async () => ({ drill: { id: "d", server_time: 1, log: [], unit: null, ...answer } }) };
  });
  root = fakeRoot();
});
afterEach(() => {
  mock.timers.reset();
  mock.restoreAll();
  delete globalThis.sessionStorage;
});

async function send(lang = "en") {
  const panel = new DrillPanel(root);
  panel.setLang(lang);
  panel.setDesk("https://desk.example");
  panel.reset(P1);
  await panel.send();
}
const part = (name) => root.querySelector(`[data-drill=${name}]`);

test("drills from one tab share an exercise, so they share the teams", async () => {
  answer = { status: "waiting", queue_position: 2 };
  await send();
  await send();
  assert.match(sent[0].exercise_id, /^[0-9a-f]{32}$/);
  assert.equal(sent[1].exercise_id, sent[0].exercise_id);
  assert.equal(sent[0].priority, P1.priority);
});

test("a waiting request shows its place in the queue and the team list", async () => {
  answer = { status: "waiting", queue_position: 2, exercise_id: "e".repeat(32) };
  await send();
  assert.match(part("status").textContent, /busy.*2/i);
  assert.equal(part("teams").hidden, false);
  assert.equal(part("teams").href, `https://desk.example/teams.html#${"e".repeat(32)}`);
  await send("tr");
  assert.match(part("status").textContent, /meşgul.*2/i);
});

test("a finished case is shown, and an older desk without a team list still works", async () => {
  answer = { status: "finished", unit: { district: "Fatih", kind: "rescue" } };
  await send();
  assert.match(part("status").textContent, /Fatih.*finished/);
  answer = { status: "arrived", unit: { district: "Fatih", kind: "rescue" } };
  await send();
  assert.equal(part("teams").hidden, true);
});
