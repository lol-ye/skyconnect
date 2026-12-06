// Walk through the demo in headless Edge (or Chrome) and save a screenshot of every screen.
//
// Usage (from the project folder):  node scripts/take_screenshots.mjs docs/screenshots/ui-before
//
// It starts scripts/screenshot_server.py on a throwaway database, signs in through the real
// login form as each seeded synthetic account, and drives the real forms. Needs Node 22+
// (built-in fetch and WebSocket) and Microsoft Edge or Google Chrome. No npm packages.
import { spawn } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";

const PROJECT = resolve(import.meta.dirname, "..");
const OUT = resolve(PROJECT, process.argv[2] || "docs/screenshots/ui-before");
const PORT = 5098;
const DEBUG_PORT = 9333;
const BASE = `http://127.0.0.1:${PORT}`;
const PASSWORD = "SkyConnect-demo"; // the shared synthetic demo password from app/seed.py

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function findBrowser() {
  const candidates = process.platform === "win32"
    ? ["C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
       "C:/Program Files/Microsoft/Edge/Application/msedge.exe",
       "C:/Program Files/Google/Chrome/Application/chrome.exe"]
    : ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
       "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
       "/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/microsoft-edge"];
  const found = candidates.find((p) => existsSync(p));
  if (!found) throw new Error("No Edge or Chrome found.");
  return found;
}

async function waitFor(url, tries = 60) {
  for (let i = 0; i < tries; i++) {
    try { const r = await fetch(url); if (r.ok) return r; } catch { /* not up yet */ }
    await sleep(250);
  }
  throw new Error(`Timed out waiting for ${url}`);
}

const python = process.platform === "win32"
  ? join(PROJECT, ".venv", "Scripts", "python.exe")
  : join(PROJECT, ".venv", "bin", "python");
const server = spawn(python, [join(PROJECT, "scripts", "screenshot_server.py"), String(PORT)], {
  env: { ...process.env, SKYCONNECT_SECRET_KEY: "screenshot-run-only" },
  stdio: "ignore",
});
const browser = spawn(findBrowser(), [
  "--headless=new", `--remote-debugging-port=${DEBUG_PORT}`,
  `--user-data-dir=${mkdtempSync(join(tmpdir(), "skyconnect-browser-"))}`,
  "--no-first-run", "--disable-extensions", "--hide-scrollbars", "about:blank",
], { stdio: "ignore" });
const cleanup = () => { server.kill(); browser.kill(); };
process.on("exit", cleanup);

// --- minimal Chrome DevTools Protocol client ---
let ws;
let nextId = 0;
const pending = new Map();
const listeners = new Set();
function send(method, params = {}, sessionId) {
  return new Promise((res, rej) => {
    const id = ++nextId;
    pending.set(id, { res, rej, method });
    ws.send(JSON.stringify({ id, method, params, sessionId }));
  });
}
function waitEvent(sessionId, method, timeout = 15000) {
  return new Promise((res, rej) => {
    const timer = setTimeout(() => { listeners.delete(fn); rej(new Error(`Timed out waiting for ${method}`)); }, timeout);
    const fn = (m) => {
      if (m.method === method && m.sessionId === sessionId) { clearTimeout(timer); listeners.delete(fn); res(m.params); }
    };
    listeners.add(fn);
  });
}

async function newPage() {
  const { browserContextId } = await send("Target.createBrowserContext");
  const { targetId } = await send("Target.createTarget", { url: "about:blank", browserContextId });
  const { sessionId } = await send("Target.attachToTarget", { targetId, flatten: true });
  await send("Page.enable", {}, sessionId);
  await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 800, deviceScaleFactor: 1, mobile: false }, sessionId);
  return sessionId;
}
async function go(s, path) {
  const loaded = waitEvent(s, "Page.loadEventFired");
  await send("Page.navigate", { url: BASE + path }, s);
  await loaded;
  await sleep(300);
}
// Run page JavaScript that triggers a navigation (a form submit) and wait for the next page.
async function act(s, js) {
  const loaded = waitEvent(s, "Page.loadEventFired");
  const r = await send("Runtime.evaluate", { expression: `(() => { ${js} })()` }, s);
  if (r.exceptionDetails) throw new Error(`Page script failed: ${r.exceptionDetails.exception?.description || js}`);
  await loaded;
  await sleep(300);
}

const captions = [];
async function shot(s, name, caption) {
  const { cssContentSize } = await send("Page.getLayoutMetrics", {}, s);
  const height = Math.max(800, Math.ceil(cssContentSize.height));
  const { data } = await send("Page.captureScreenshot", {
    format: "png", captureBeyondViewport: true,
    clip: { x: 0, y: 0, width: 1280, height, scale: 1 },
  }, s);
  writeFileSync(join(OUT, `${name}.png`), Buffer.from(data, "base64"));
  captions.push(`| \`${name}.png\` | ${caption} |`);
  console.log(`saved ${name}.png`);
}

const fill = (sel, value) => `document.querySelector(${JSON.stringify(sel)}).value = ${JSON.stringify(value)};`;
async function login(s, email, password = PASSWORD) {
  await go(s, "/login");
  await act(s, `${fill("#email", email)} ${fill("#password", password)}
    document.querySelector("#email").form.querySelector("button[type=submit]").click();`);
}
// The form whose action ends with `suffix` (and optionally contains a field), so steps survive restyling.
const formJs = (suffix, extra = "") =>
  `[...document.forms].find(f => f.action.endsWith(${JSON.stringify(suffix)}) ${extra})`;

async function main() {
  mkdirSync(OUT, { recursive: true });
  await waitFor(`${BASE}/login`);
  const version = await (await waitFor(`http://127.0.0.1:${DEBUG_PORT}/json/version`)).json();
  ws = new WebSocket(version.webSocketDebuggerUrl);
  await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; });
  ws.onmessage = (e) => {
    const m = JSON.parse(e.data);
    if (m.id && pending.has(m.id)) {
      const { res, rej, method } = pending.get(m.id);
      pending.delete(m.id);
      m.error ? rej(new Error(`${method}: ${m.error.message}`)) : res(m.result);
    } else listeners.forEach((fn) => fn(m));
  };

  // 1. Login
  const anon = await newPage();
  await go(anon, "/login");
  await shot(anon, "01-login", "Login page");
  await act(anon, `${fill("#email", "pat.rivera@example.test")} ${fill("#password", "wrong-password")}
    document.querySelector("#email").form.querySelector("button[type=submit]").click();`);
  await shot(anon, "02-login-wrong-password", "Wrong password: generic error that doesn't say which field was wrong");

  // 2. Dispatcher
  const dana = await newPage();
  await login(dana, "dana.ops@example.test");
  await shot(dana, "03-dispatch-dashboard", "Dispatcher dashboard before any delay");
  const delayForm = formJs("/dispatch/flights/101/delay");
  await act(dana, `const f = ${delayForm}; f.minutes.value = "-30"; f.reason.value = "Weather"; f.submit();`);
  await shot(dana, "04-dispatch-invalid-delay", "Input validation: a delay of -30 minutes is rejected");
  await go(dana, "/dispatch/");
  await act(dana, `const f = ${delayForm}; f.minutes.value = "180"; f.reason.value = "Thunderstorms at MIA"; f.submit();`);
  await shot(dana, "05-dispatch-after-delay", "SC101 delayed by 3 hours and marked at risk");

  // 3. Passenger workflow
  const pat = await newPage();
  await login(pat, "pat.rivera@example.test");
  await shot(pat, "06-passenger-inbox", "Passenger inbox with the delay notice");
  await go(pat, "/passenger/bookings/1/alternatives");
  await shot(pat, "07-passenger-alternatives", "Alternative flights for the delayed booking");
  await act(pat, `const f = ${formJs("/passenger/bookings/1/rebook", '&& f.to_flight_id.value === "105"')};
    f.querySelector("button[type=submit]").click();`);
  await shot(pat, "08-passenger-confirmation", "Rebooking confirmation on SC105");

  // 4. Authorization
  await go(pat, "/crew/");
  await shot(pat, "09-forbidden", "A passenger opening the scheduler page gets 403");
  await go(pat, "/passenger/bookings/2/alternatives");
  await shot(pat, "10-not-found", "Another passenger's booking ID gets 404");

  // Language switch (stretch). Only when the app offers more than English (PASSENGER_LANGUAGES).
  await go(pat, "/passenger/");
  const { result: switcher } = await send("Runtime.evaluate", { expression: `!!${formJs("/passenger/language")}` }, pat);
  if (switcher.value) {
    await act(pat, `const f = ${formJs("/passenger/language")}; f.lang.value = "es";
      f.querySelector("button[type=submit]").click();`);
    await shot(pat, "11-passenger-inbox-spanish", "Passenger inbox in Spanish");
  } else {
    console.log("skipped 11-passenger-inbox-spanish: no language switcher (English only)");
  }

  // 5. Failure handling: reservation outage
  await go(dana, "/dispatch/");
  await act(dana, `${formJs("/dispatch/reservation-outage")}.querySelector("button[type=submit]").click();`);
  await shot(dana, "12-dispatch-outage-on", "Dispatcher turns on the reservation-system outage");
  const ari = await newPage();
  await login(ari, "ari.vale@example.test");
  await go(ari, "/passenger/bookings/2/alternatives");
  await act(ari, `const f = ${formJs("/passenger/bookings/2/rebook", '&& f.to_flight_id.value === "105"')};
    f.querySelector("button[type=submit]").click();`);
  await shot(ari, "13-passenger-outage-error", "Rebooking during the outage: friendly error, booking unchanged");

  // 6. Crew workflow
  const sam = await newPage();
  await login(sam, "sam.sched@example.test");
  await shot(sam, "14-crew-home", "Scheduler's flight list");
  await go(sam, "/crew/flights/205");
  await shot(sam, "15-crew-flight", "Crew page for SC205 before any assignment");
  const assignForm = formJs("/crew/flights/205/assignments", "&& f.crew_id && f.crew_id.tagName === 'SELECT'");
  await act(sam, `const f = ${assignForm}; f.crew_id.value = "1"; f.querySelector("button[type=submit]").click();`);
  await shot(sam, "16-crew-blocked", "Jordan Lee after 8 hours of rest: Part 117 rule 2 blocks the assignment");
  const overrideForm = `[...document.forms].find(f => /\\/crew\\/assignments\\/\\d+\\/override$/.test(f.action) && f.crew_id.tagName === 'SELECT')`;
  await act(sam, `const f = ${overrideForm}; f.crew_id.value = "1"; f.reason.value = ""; f.submit();`);
  await shot(sam, "17-crew-override-no-reason", "An override without a reason is refused");
  await act(sam, `const f = ${overrideForm}; f.crew_id.value = "1"; f.reason.value = "Short-staffed tonight"; f.submit();`);
  await shot(sam, "18-crew-override-blocked", "An override with a reason is still blocked and logged");
  await act(sam, `const f = [...document.forms].find(f => f.classList.contains("suggestion") || /Replace with/.test(f.textContent));
    f.reason.value = "Compliant replacement"; f.querySelector("button[type=submit]").click();`);
  await shot(sam, "19-crew-replacement-approved", "Picking the suggested compliant pilot gets approved");
  await go(sam, "/crew/");
  await shot(sam, "20-crew-home-after", "Flight list after the crew workflow");
  await go(sam, "/audit/");
  await shot(sam, "21-audit-log", "Audit log with every step");

  writeFileSync(join(OUT, "README.md"),
    `# Screenshots: ${OUT.split(/[\\/]/).pop()}\n\nTaken ${new Date().toISOString().slice(0, 16)} UTC by \`scripts/take_screenshots.mjs\` ` +
    `on a throwaway database with the synthetic seed data.\n\n| File | Screen |\n|---|---|\n${captions.join("\n")}\n`);
}

main().then(() => { cleanup(); process.exit(0); }, (err) => { console.error(err.message); cleanup(); process.exit(1); });
