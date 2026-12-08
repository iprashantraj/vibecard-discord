// Shows "Playing Claude Code" on your Discord profile while Claude Code runs, following
// what Claude is doing as recorded by hook.js. Started by hook.js at session start; exits
// on its own once no Claude Code process is left. Talks to the Discord desktop app over
// its local IPC socket, so it needs no npm packages.
import { execSync } from "node:child_process";
import { randomUUID } from "node:crypto";
import { readdirSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import { connect as netConnect } from "node:net";
import { homedir, tmpdir } from "node:os";
import { join } from "node:path";

const DATA = join(homedir(), ".claude", "cute-discord-card");
const read = (f) => { try { return JSON.parse(readFileSync(join(DATA, f), "utf8")); } catch { return null; } };

// One instance only: further sessions reuse the running one.
const PIDFILE = join(DATA, "presence.pid");
try { process.kill(Number(readFileSync(PIDFILE, "utf8")), 0); process.exit(0); } catch {}
writeFileSync(PIDFILE, String(process.pid));
const cleanup = () => { try { if (readFileSync(PIDFILE, "utf8") === String(process.pid)) rmSync(PIDFILE); } catch {} };

// The Discord app the card belongs to. Its name is overridden to "Claude Code" below.
const DEFAULT_APP_ID = "1579960587775901729";

// ---- Discord IPC: frames are [op int32 LE][length int32 LE][JSON] ----
const OP = { HANDSHAKE: 0, FRAME: 1, CLOSE: 2 };
let sock = null, ready = false;

function ipcPaths() {
  if (process.platform === "win32") return [...Array(10).keys()].map((i) => `\\\\?\\pipe\\discord-ipc-${i}`);
  const base = process.env.XDG_RUNTIME_DIR || process.env.TMPDIR || process.env.TMP || process.env.TEMP || tmpdir();
  const dirs = [base, join(base, "app", "com.discordapp.Discord"), join(base, "snap.discord")];
  return dirs.flatMap((d) => [...Array(10).keys()].map((i) => join(d, `discord-ipc-${i}`)));
}

function send(op, payload) {
  const json = Buffer.from(JSON.stringify(payload));
  const head = Buffer.alloc(8);
  head.writeInt32LE(op, 0);
  head.writeInt32LE(json.length, 4);
  sock?.write(Buffer.concat([head, json]));
}

function connect(appId, paths = ipcPaths()) {
  if (!paths.length) return;
  const s = netConnect(paths[0]);
  s.once("error", () => { s.destroy(); if (sock === null) connect(appId, paths.slice(1)); });
  s.once("connect", () => {
    sock = s;
    send(OP.HANDSHAKE, { v: 1, client_id: appId });
    let buf = Buffer.alloc(0);
    s.on("data", (d) => {
      buf = Buffer.concat([buf, d]);
      while (buf.length >= 8 && buf.length >= 8 + buf.readInt32LE(4)) {
        const op = buf.readInt32LE(0), len = buf.readInt32LE(4);
        const msg = JSON.parse(buf.subarray(8, 8 + len).toString());
        buf = buf.subarray(8 + len);
        if (op === OP.FRAME && msg.evt === "READY") { ready = true; shown = ""; lastSent = 0; update(); }
        if (op === OP.CLOSE) s.destroy();
      }
    });
    s.once("close", () => { if (sock === s) { sock = null; ready = false; } });
  });
}

const setActivity = (activity) => send(OP.FRAME, { cmd: "SET_ACTIVITY", args: { pid: process.pid, activity }, nonce: randomUUID() });

// ---- What the card shows ----
// Animated Clawd GIFs from https://github.com/khiqwq/clawd-400 (CC BY 4.0).
const gif = (name) => `https://raw.githubusercontent.com/khiqwq/clawd-400/main/gifs/${name}.gif`;
const isLateNight = () => new Date().getHours() < 5;
const hourLabel = () => `${new Date().getHours() || 12} AM`;
const STATES = {
  waiting:  { text: "Waiting for the next prompt", image: gif("173_dev_laptop_front") },
  thinking: { text: "Thinking…",                  image: gif("190_dev_thinking") },
  editing:  { text: (s) => s.file ? `Editing ${s.file}` : "Editing code", image: gif("018_desk_typing") },
  reading:  { text: "Reading the code",            image: gif("022_read_glasses") },
  running:  { text: "Running commands",            image: gif("174_dev_terminal") },
  testing:  { text: "Running tests",               image: gif("179_dev_test_suite") },
  git:      { text: "Doing git things",            image: gif("181_dev_git_merge") },
  web:      { text: "Searching the web",           image: gif("207_dev_wifi_search") },
  agent:    { text: "Working with a subagent",     image: gif("194_dev_pair_program") },
  coffee:   { text: "Coffee break ☕",             image: gif("020_desk_coffee") },
  dozing:   { text: "Dozing off…",                 image: gif("023_read_doze") },
  // Shown for FLASH_MS after a command finishes.
  passed:   { text: "Tests passed ✅",             image: gif("056_emo_victory_dance") },
  failed:   { text: "Tests failed… this is fine 🔥", image: gif("185_dev_this_is_fine") },
  shipped:  { text: "Shipped it 🚀",               image: gif("196_dev_ship_it") },
  bug:      { text: "Squashing a bug 🐛",          image: gif("176_dev_bug_squash") },
  // Waiting between midnight and 5 AM.
  latenight: { text: () => `Coding at ${hourLabel()} 🌙`, image: gif("109_emo_yawn") },
};
const FLASH_MS = 20_000;
const COFFEE_AFTER = 5 * 60_000;
const DOZE_AFTER = 30 * 60_000;
const MIN_GAP = 5_000; // Discord allows about 5 activity updates per 20 s
const ROTATE = 15_000;

function currentState() {
  const s = read("state.json") || { state: "waiting", at: Date.now() };
  const f = read("flash.json");
  if (f && Date.now() - f.at < FLASH_MS && STATES[f.state]) return { ...s, state: f.state };
  const idle = Date.now() - s.at;
  if (idle > DOZE_AFTER) return { ...s, state: "dozing" };
  if (idle > COFFEE_AFTER) return { ...s, state: "coffee" };
  if (!STATES[s.state] || s.state === "waiting") return { ...s, state: isLateNight() ? "latenight" : "waiting" };
  return s;
}

const dateOf = (d) => new Date(d).toLocaleDateString("en-CA");
function todayStats() {
  const st = read("stats.json") || {};
  return st.date === dateOf(Date.now()) ? st : { days: st.days };
}

// Days Claude Code was used before the plugin was installed, from session transcript dates.
const pastDays = new Set();
try {
  const root = join(homedir(), ".claude", "projects");
  for (const dir of readdirSync(root)) {
    for (const f of readdirSync(join(root, dir))) {
      if (!f.endsWith(".jsonl")) continue;
      const st = statSync(join(root, dir, f));
      pastDays.add(dateOf(st.birthtimeMs)).add(dateOf(st.mtimeMs));
    }
  }
} catch {}

// Consecutive days up to today (or up to yesterday, if today has no activity yet).
function streak(days) {
  const used = new Set([...pastDays, ...(days || [])]);
  const d = new Date();
  if (!used.has(dateOf(d))) d.setDate(d.getDate() - 1);
  let n = 0;
  while (used.has(dateOf(d))) { n++; d.setDate(d.getDate() - 1); }
  return n;
}

// "claude-opus-5-5" -> "Opus 5.5", "claude-sonnet-4-20250514" -> "Sonnet 4"
function modelName(id) {
  const m = /^claude-([a-z]+)-(\d+)(?:-(\d{1,2})(?!\d))?/.exec(id || "");
  return m ? `${m[1][0].toUpperCase()}${m[1].slice(1)} ${m[2]}${m[3] ? `.${m[3]}` : ""}` : null;
}

// Second line rotates every 15 s through: project · branch, model, prompts today,
// lines changed today, streak, and a late-night note.
function secondLine(s) {
  const st = todayStats();
  const n = st.prompts || 0;
  const model = modelName(s.model);
  const days = streak(st.days);
  const lines = [
    s.project ? `in ${s.project}${s.branch ? ` · ${s.branch}` : ""}` : "Coding with Claude",
    model && `Using ${model}`,
    n && `${n} prompt${n === 1 ? "" : "s"} today`,
    (st.added || st.removed) && `+${st.added || 0} / −${st.removed || 0} lines today`,
    days > 1 && `🔥 ${days}-day streak`,
    isLateNight() && `🌙 ${hourLabel()} coding session`,
  ].filter(Boolean);
  return lines[Math.floor(Date.now() / ROTATE) % lines.length];
}

// private_folders: comma-separated folder paths (~ allowed) or project names to hide.
function isPrivate(s, opt) {
  return (opt.private_folders || "").split(",").map((x) => x.trim()).filter(Boolean).some((entry) => {
    const path = entry.replace(/^~(?=[\\/]|$)/, homedir()).replace(/[\\/]+$/, "");
    return entry === s.project || (s.root && (s.root === path || s.root.startsWith(path + "/") || s.root.startsWith(path + "\\")));
  });
}

function paused() {
  const p = read("pause.json");
  return !!p && (p.until === null || Date.now() < p.until);
}

const startTimestamp = Date.now();
let shown = "", lastSent = 0;

function update() {
  if (!ready || Date.now() - lastSent < MIN_GAP) return;
  if (paused()) {
    if (shown !== "paused") { shown = "paused"; lastSent = Date.now(); setActivity(null); }
    return;
  }
  const opt = read("options.json") || {};
  let s = currentState();
  if (isPrivate(s, opt)) s = { ...s, project: "a private project", branch: null, file: null };
  const def = STATES[s.state];
  const details = typeof def.text === "function" ? def.text(s) : def.text;
  const state = secondLine(s);
  const image = s.state === "waiting" && opt.waiting_image ? opt.waiting_image : def.image;
  const button = opt.button_url && /^https?:\/\//.test(opt.button_url)
    ? [{ label: (opt.button_label || "My GitHub").slice(0, 32), url: opt.button_url }] : undefined;
  const key = JSON.stringify([details, state, image, button]);
  if (key === shown) return;
  shown = key; lastSent = Date.now();
  setActivity({
    type: 0,
    name: "Claude Code",
    details, state,
    timestamps: { start: startTimestamp },
    assets: { large_image: image, large_text: "Claude Code" },
    ...(button && { buttons: button }),
  });
}

// ---- Lifecycle ----
function claudeRunning() {
  try {
    if (process.platform === "win32") return execSync('tasklist /FI "IMAGENAME eq claude.exe" /NH', { encoding: "utf8" }).includes("claude.exe");
    execSync("pgrep -x claude", { stdio: "ignore" });
    return true;
  } catch { return false; }
}

const appId = () => (read("options.json") || {}).application_id || DEFAULT_APP_ID;
connect(appId());
setInterval(update, 1_000);
setInterval(() => {
  if (!claudeRunning()) { cleanup(); process.exit(0); }
  if (!sock) connect(appId()); // Discord may have been closed or not started yet
}, 15_000);
process.on("SIGTERM", () => { cleanup(); process.exit(0); });
