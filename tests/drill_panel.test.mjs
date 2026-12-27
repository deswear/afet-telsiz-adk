// Run with: node --test tests/drill_panel.test.mjs
import assert from "node:assert/strict";
import { afterEach, beforeEach, mock, test } from "node:test";
import { DrillPanel } from "../static/drill-panel.js";

const P1 = { priority: "P1_LIFE_THREAT", people_count: 3 };
const P2 = { priority: "P2_VULNERABLE_EVAC", people_count: 2 };

// Just enough of a page: each part is made the first time the panel looks for it.
function fakeRoot() {
  const parts = {};
  return {
    hidden: false,
    part: (selector) => (parts[selector] ??= {
      textContent: "",
      hidden: false,
      addEventListener(_, fn) { this.click = fn; },
      replaceChildren() {},
    }),
    querySelector(selector) { return this.part(selector); },
  };
}

let sent, root, panel;
beforeEach(() => {
  mock.timers.enable({ apis: ["setInterval", "Date"] });
  sent = [];
  mock.method(globalThis, "fetch", async (url, init) => {
    sent.push(JSON.parse(init.body));
    return { ok: false, status: 503, json: async () => ({}) };
  });
  root = fakeRoot();
  panel = new DrillPanel(root);
  panel.setDesk("https://desk.example");
});
afterEach(() => {
  mock.timers.reset();
  mock.restoreAll();
});
const wait = (seconds) => { for (let i = 0; i < seconds; i++) mock.timers.tick(1000); };

test("a life threat run by a person is sent once after 10 seconds", () => {
  panel.reset(P1, true);
  assert.equal(root.part("[data-drill=countdown]").hidden, false);
  assert.match(root.part("[data-drill=seconds]").textContent, /10/);
  wait(9);
  assert.deepEqual(sent, []);
  wait(1);
  assert.deepEqual(sent.map(({ exercise_id, ...request }) => request), [P1]);
  assert.equal(root.part("[data-drill=countdown]").hidden, true);
  wait(30);
  assert.equal(sent.length, 1);
});

test("Stop keeps the drill from being sent", () => {
  panel.reset(P1, true);
  wait(5);
  root.part("[data-drill=stop]").click();
  wait(30);
  assert.deepEqual(sent, []);
  assert.equal(root.part("[data-drill=countdown]").hidden, true);
  assert.match(root.part("[data-drill=message]").textContent, /Stopped/);
});

test("sending by hand ends the countdown", () => {
  panel.reset(P1, true);
  wait(3);
  root.part("button.primary").click();
  wait(30);
  assert.equal(sent.length, 1);
});

test("no countdown for other priorities, or when no person ran the report", () => {
  panel.reset(P2, true);
  wait(30);
  panel.reset(P1);
  wait(30);
  assert.deepEqual(sent, []);
});

test("a new report ends the countdown of the one before", () => {
  panel.reset(P1, true);
  wait(5);
  panel.reset(P2, true);
  wait(30);
  assert.deepEqual(sent, []);
});

test("nothing is counted down without a drill desk", () => {
  panel.setDesk("");
  panel.reset(P1, true);
  wait(30);
  assert.deepEqual(sent, []);
});
