// dashboard-ui.mjs <url> <directory of the stand-ins> <directory for pictures>
// Clicks through the dashboard in headless Chromium, over its debugging
// protocol. Started by dashboard-ui.sh.
import { spawn } from "node:child_process";
import fs from "node:fs";

const [, , url, fake, out] = process.argv;
const PORT = 9377;
const profile = `${process.env.CHROMIUM_DIR}/dashboard-ui-${process.pid}`;
fs.mkdirSync(profile, { recursive: true });
const chromium = spawn(process.env.CHROMIUM, [
  "--headless", "--disable-gpu", "--hide-scrollbars", "--lang=en-GB",
  `--remote-debugging-port=${PORT}`, `--user-data-dir=${profile}/profile`, "about:blank",
], { stdio: "ignore", env: { ...process.env, LANGUAGE: "en_GB" } });

const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
let failures = 0;
const ok = (name, passed) => {
  if (!passed) failures++;
  console.log(passed ? "ok  " : "FAIL", name);
};

// ---- the browser

let socket, lastId = 0;
const answers = {}, messages = [];

async function connect() {
  let target;
  for (let i = 0; i < 60 && !target; i++) {
    await wait(250);
    try {
      target = (await (await fetch(`http://127.0.0.1:${PORT}/json`)).json()).find((t) => t.type === "page");
    } catch { /* not up yet */ }
  }
  if (!target) throw new Error("Chromium did not start");
  socket = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((resolve) => { socket.onopen = resolve; });
  socket.onmessage = (event) => {
    const m = JSON.parse(event.data);
    if (m.id) answers[m.id](m.result ?? m.error);
    else if (["Runtime.exceptionThrown", "Log.entryAdded", "Runtime.consoleAPICalled"].includes(m.method)) {
      messages.push(JSON.stringify(m.params).slice(0, 300));
    }
  };
}

const call = (method, params = {}) => new Promise((resolve) => {
  answers[++lastId] = resolve;
  socket.send(JSON.stringify({ id: lastId, method, params }));
});
const js = async (expression) =>
  (await call("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true })).result?.value;
const until = async (expression, tries = 60) => {
  for (let i = 0; i < tries; i++) {
    if (await js(expression)) return true;
    await wait(200);
  }
  return false;
};

const KEYS = { ArrowRight: 39, Enter: 13 };
async function press(key) {
  for (const type of ["keyDown", "keyUp"]) {
    const text = key === "Enter" && type === "keyDown" ? { text: "\r" } : {};
    await call("Input.dispatchKeyEvent", { type, key, code: key, windowsVirtualKeyCode: KEYS[key], ...text });
  }
}

const resize = (width, height = 900) =>
  call("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 2, mobile: false });
async function fitHeight() {
  await resize(1240, 100);
  await resize(1240, await js("document.documentElement.scrollHeight"));
  await wait(300);
}
async function picture(name) {
  const height = await js("document.documentElement.scrollHeight");
  const width = await js("innerWidth");
  const shot = await call("Page.captureScreenshot",
    { clip: { x: 0, y: 0, width, height, scale: 1 }, captureBeyondViewport: true });
  fs.writeFileSync(`${out}/${name}.png`, Buffer.from(shot.data, "base64"));
}

// ---- the page

const click = (id) => js(`document.getElementById("${id}").click()`);
const focus = (id) => js(`document.getElementById("${id}").focus()`);
const text = (id) => js(`document.getElementById("${id}").innerText`);
const focused = () => js("document.activeElement.id");
const connection = (words) =>
  until(`document.getElementById("connection").innerText.includes(${JSON.stringify(words)})`);
const setHash = (address) => js(`location.hash = ${JSON.stringify(new URL(address).hash)}`);

async function tabs(once) {
  await call("Page.navigate", { url: once });
  ok("one-time code: reading", await until('document.querySelector("#projects td")'));
  await wait(500);
  ok("monitor first", await js(
    '!document.getElementById("monitor").hidden && document.getElementById("manage").hidden'));
  ok("broker's start names its projects", (await text("intercom")).includes("broker started, for: api, webshop"));
  await fitHeight();
  await picture("monitor");

  await focus("tab-monitor");
  await press("ArrowRight");
  ok("arrow key", await js('!document.getElementById("manage").hidden') && await focused() === "tab-manage");
  await js("document.activeElement.blur()");
  await fitHeight();
  await picture("manage");
  await resize(500);
  await picture("manage-500");
  ok("no sideways scroll at 500", await js("document.documentElement.scrollWidth <= 500"));
  await resize(1240);
  await call("Page.reload");
  ok("tab survives reload", await until(
    'document.querySelector("#do-stop") && !document.getElementById("manage").hidden'));
}

async function actions() {
  await focus("do-stop");
  await press("Enter");
  await wait(200);
  ok("asks, Cancel focused", await focused() === "ask-no");
  console.log("     " + (await text("power")).replaceAll("\n", " | "));
  await picture("ask");
  await wait(2500);
  ok("still focused after readings", await focused() === "ask-no");
  await press("Enter");
  await wait(200);
  ok("cancel", await focused() === "do-stop" && fs.readFileSync(`${fake}/state`, "utf8").trim() === "running");

  await click("do-check");
  await wait(700);
  ok("busy", await js(
    'document.getElementById("do-stop").disabled && document.getElementById("do-update").disabled'));
  ok("lists fetched", await until('document.getElementById("updates").innerText.includes("lists were fetched")'));

  await click("do-stop");
  await click("ask-yes");
  ok("off", await until('document.getElementById("connection").innerText == "The VM is off"'));
  await wait(500);
  ok("start offered", await js(
    '!document.getElementById("do-start").disabled && document.getElementById("do-stop").disabled'));
  await picture("off");
  await click("do-start");
  ok("on again", await until('document.getElementById("connection").innerText.startsWith("Live")'));
  await click("do-restart");
  await click("ask-yes");
  ok("restarted", await until('document.getElementById("power").innerText.includes("was restarted")'));
}

async function snapshots() {
  const asked = () => fs.existsSync(`${fake}/playbook.log`)
    ? fs.readFileSync(`${fake}/playbook.log`, "utf8").trim().split("\n") : [];
  const type = (value) => call("Input.insertText", { text: value });
  ok("restore command", (await text("snapshots")).includes(
    "snapshot --limit sandbox-vm -e snapshot_action=restore -e snapshot_name=base"));
  await focus("do-snapshot");
  await press("Enter");
  await wait(200);
  ok("snapshot asks, name focused", await focused() === "ask-name");
  await press("Enter");
  await wait(300);
  ok("Enter in the name takes nothing", asked().length === 0 && await focused() === "ask-name");
  await type("base");
  await js('document.getElementById("ask-name").setSelectionRange(1, 2)');
  fs.writeFileSync(`${fake}/lines`, fs.readFileSync(`${fake}/lines`, "utf8").replace('"docs", ', ""));
  await js('delete drawn.snapshots; show(shown)');
  await wait(2500);
  ok("name, cursor and focus survive a redraw", await js(
    '(() => { const n = document.activeElement; return n.id === "ask-name" && n.value === "base" && n.selectionStart === 1 && n.selectionEnd === 2; })()'));
  await picture("ask-snapshot");
  await resize(500);
  ok("no sideways scroll at 500, asking", await js("document.documentElement.scrollWidth <= 500"));
  await picture("ask-snapshot-500");
  await resize(1240);
  await click("ask-yes");
  ok("a name in use is refused", await until(
    'document.getElementById("snapshots").innerText.includes("there is a snapshot base already")'));
  ok("and stays in the field", await js('document.getElementById("ask-name").value === "base"') && asked().length === 0);
  await picture("refused");
  ok("the refusal alone is in the console", messages.length === 1 && messages[0].includes("409"));
  messages.length = 0;
  await click("ask-no");
  ok("cancel focuses its button", await focused() === "do-snapshot");
  await click("do-snapshot");
  ok("the name is empty again", await js('document.getElementById("ask-name").value === ""'));
  await focus("ask-name");
  await type("pre-session");
  await click("ask-yes");
  ok("snapshot running", await connection("Taking a snapshot"));
  await picture("taking");
  ok("snapshot taken", await until('document.getElementById("snapshots").innerText.includes("The snapshot was taken")'));
  ok("with the name", asked().length === 1 && asked()[0].endsWith("-e snapshot_action=take -e snapshot_name=pre-session"));
}

async function tree() {
  const list = (snapshots, current) => fs.writeFileSync(`${fake}/snapshots`, snapshots.map(([key, name]) =>
    `SnapshotName${key}="${name}"\nSnapshotUUID${key}="${name}"\n`).join("") + `CurrentSnapshotUUID="${current}"\n`);
  const pin = (pinned) => fs.writeFileSync(`${fake}/work/inventory.json`, JSON.stringify({
    _meta: { hostvars: { "sandbox-vm": { snapshot_pinned: pinned } } }, agent_sandbox: { hosts: ["sandbox-vm"] } }));
  // each row's name with its notes, and the classes of its lines
  const rows = () => js(`[...document.querySelectorAll("#snapshots .node")].map((n) =>
    [...n.querySelectorAll("i")].map((i) => i.className).join("|") + ": " + n.innerText.replace(/\\s+/g, " ")).join("; ")`);
  const type = (value) => call("Input.insertText", { text: value });
  const says = (words) => until(`document.getElementById("snapshots").innerText.includes(${JSON.stringify(words)})`);

  ok("the tree, with its pin", await rows()
    === ": base baseline; on turn: before-upgrade pinned; turn: new-cart current");
  await click("do-snapshot");
  ok("the question names the pinned one", await says("Pinned, so they stay: before-upgrade."));
  await click("ask-no");

  const reload = async () => {
    await call("Page.reload");
    await until('document.querySelector("#snapshots .body p, #snapshots .node")');
  };
  await wait(1500);     // the question's own read of the inventory
  pin(["before-upgrade", "gone", "<b>x</b>"]);
  await wait(2500);
  ok("a changed pin waits", !(await text("snapshots")).includes("gone"));
  const start = Date.now();
  await reload();
  ok("a reload shows it; one without a snapshot too", await says("Pinned, but not there: gone, <b>x</b>"));
  console.log("     after", Date.now() - start, "ms");
  await click("do-snapshot");
  ok("the question names only those there", await says("Pinned, so they stay: before-upgrade."));
  await click("ask-no");
  pin(["before-upgrade", "gone", "<b>x</b>", "new-cart"]);
  await click("do-snapshot");
  await type("half-a-na");
  ok("the question reads the pins anew", await says("Pinned, so they stay: before-upgrade, new-cart."));
  ok("and keeps the name typed meanwhile", await js(
    'document.activeElement.id === "ask-name" && document.activeElement.value === "half-a-na"'));
  await click("ask-no");
  await picture("pins");
  pin("{{ mine }}");
  await reload();
  ok("a template says so", await says("The pins can't be read") && !(await text("snapshots")).includes("pinned\n"));

  const long = "a-name-as-long-as-one-can-be-".padEnd(63, "x"), chain = [["", "base"], ["-1", "left"], ["-1-1", "left-1"]];
  for (let i = 1; i <= 8; i++) chain.push(["-2" + "-1".repeat(i - 1), i === 8 ? long : "step-" + i]);
  pin(["step-3"]);
  list(chain, long);
  await reload();
  ok("deep down", await says(long));
  ok("lines go on beside a branch", (await rows()).includes("; on turn: left; on|turn: left-1; turn: step-1; gap|turn: step-2"));
  ok("no more than six levels of lines", await js(
    'Math.max(...[...document.querySelectorAll("#snapshots .node")].map((n) => n.querySelectorAll("i").length)) === 6')
    && await js('document.querySelectorAll("#snapshots .deep").length === 2'));
  await js("document.activeElement.blur()");
  await picture("tree");
  await resize(500);
  await wait(300);
  ok("no sideways scroll at 500, the page", await js("document.documentElement.scrollWidth <= 500"));
  ok("no sideways scroll at 500, the table", await js(
    '(() => { const t = document.querySelector("#snapshots .scroll"); return t.scrollWidth <= t.clientWidth; })()'));
  await picture("tree-500");
  await resize(1240);
  fs.writeFileSync(`${fake}/snapshots`, "");
  ok("no snapshots, and a pin", await says("The first one is the baseline") && await says("Pinned, but not there: step-3"));
}

async function access(once) {
  ok("console empty", messages.length === 0);
  messages.forEach((m) => console.log(m));
  ok("no code left in the URL", await js('location.hash == "" && location.pathname == "/"'));
  await js('sessionStorage.setItem("token", "stale")');
  await call("Page.reload");
  ok("wrong token says so", await connection("not valid any more"));
  await setHash(url);
  ok("printed URL pasted into the same tab", await connection("Live"));
  await js('location.hash = "#code=wrong"');
  ok("wrong code says so", await connection("Open the URL that agentbox-web printed"));
  await setHash(url);
  ok("printed URL after it", await connection("Live"));
  await setHash(once);
  ok("code used twice says so", await connection("used twice"));
  await picture("twice");
  await setHash(url);
  ok("printed URL dropped too", await connection("not valid any more"));
}

try {
  await connect();
  for (const domain of ["Runtime", "Log", "Page"]) await call(`${domain}.enable`);
  await call("Emulation.setLocaleOverride", { locale: "en-GB" });
  await resize(1240);
  const once = fs.readFileSync(`${fake}/onetime`, "utf8");
  await tabs(once);
  await actions();
  await snapshots();
  await tree();
  await access(once);
} finally {
  chromium.kill();
  await wait(800);
  fs.rmSync(profile, { recursive: true, force: true });
}
console.log("failures:", failures);
process.exit(failures ? 1 : 0);
