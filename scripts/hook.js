// Claude Code hook for the Discord presence plugin.
// Records what Claude is doing in ~/.claude/cute-discord-card/ for presence.js to show,
// and starts presence.js when a session starts. Never blocks Claude: errors are
// swallowed and the hook always exits 0.
import { spawn } from "node:child_process";
import { closeSync, fstatSync, mkdirSync, openSync, readFileSync, readSync, statSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { basename, dirname, join, resolve } from "node:path";

const DATA = join(homedir(), ".claude", "cute-discord-card");

const EDIT_TOOLS = ["Edit", "Write", "MultiEdit", "NotebookEdit"];
const READ_TOOLS = ["Read", "Grep", "Glob", "LS"];
const WEB_TOOLS = ["WebFetch", "WebSearch"];

function stateFor(e) {
  const tool = e.tool_name || "";
  const input = e.tool_input || {};
  switch (e.hook_event_name) {
    case "UserPromptSubmit": return { state: "thinking" };
    case "Stop": case "SessionStart": return { state: "waiting" };
    case "PreToolUse":
      if (EDIT_TOOLS.includes(tool)) return { state: "editing", file: basename(input.file_path || input.notebook_path || "") };
      if (READ_TOOLS.includes(tool)) return { state: "reading" };
      if (WEB_TOOLS.includes(tool)) return { state: "web" };
      if (tool === "Task" || tool === "Agent") return { state: "agent" };
      if (tool === "Bash") {
        const cmd = input.command || "";
        if (TEST_CMD.test(cmd)) return { state: "testing" };
        if (/^\s*git\b/.test(cmd)) return { state: "git" };
        return { state: "running" };
      }
      return null; // other tools: keep the current state
  }
  return null;
}

// Outcome of a finished command, shown briefly on top of the current state.
const TEST_CMD = /\b(test|pytest|jest|vitest|mocha|cargo test|go test)\b/;
function resultFor(e) {
  if (e.tool_name !== "Bash") return null;
  const cmd = (e.tool_input || {}).command || "";
  const ok = e.hook_event_name === "PostToolUse";
  if (!ok && e.hook_event_name !== "PostToolUseFailure") return null;
  if (TEST_CMD.test(cmd)) return ok ? "passed" : "failed";
  if (ok && /^\s*git\s+(commit|push)\b/.test(cmd)) return "shipped";
  if (!ok) return "bug";
  return null;
}

// Repo name and branch, read from .git/HEAD directly (no git subprocess, so the hook stays fast).
function projectOf(dir) {
  for (let d = dir; d && d !== dirname(d); d = dirname(d)) {
    try {
      let git = join(d, ".git");
      if (statSync(git).isFile()) git = resolve(d, readFileSync(git, "utf8").replace("gitdir:", "").trim()); // worktree
      const head = readFileSync(join(git, "HEAD"), "utf8").trim();
      const branch = head.startsWith("ref: refs/heads/") ? head.slice(16) : head.slice(0, 7); // detached: short sha
      return { project: basename(d), branch, root: d };
    } catch {}
  }
  return { project: basename(dir), root: dir };
}

// Model of the latest reply, e.g. "claude-opus-5-5", from the last 64 KB of the session transcript.
function modelOf(transcript) {
  try {
    const fd = openSync(transcript, "r");
    const size = fstatSync(fd).size, len = Math.min(size, 65536), buf = Buffer.alloc(len);
    readSync(fd, buf, 0, len, size - len);
    closeSync(fd);
    const all = [...buf.toString("utf8").matchAll(/"model":"(claude-[^"]+)"/g)];
    return all.length ? all[all.length - 1][1] : undefined;
  } catch { return undefined; }
}

// Daily stats in .presence-stats.json: prompts and lines changed reset at local midnight;
// `days` lists the dates Claude Code was used, for the streak.
const today = () => new Date().toLocaleDateString("en-CA");
function updateStats(dir, change) {
  const file = join(dir, "stats.json");
  let st = {};
  try { st = JSON.parse(readFileSync(file, "utf8")); } catch {}
  if (st.date !== today()) st = { days: st.days, date: today() };
  st = { prompts: 0, added: 0, removed: 0, ...st, days: st.days || [] };
  change(st);
  if (!st.days.includes(st.date)) st.days = [...st.days, st.date].slice(-400);
  writeFileSync(file, JSON.stringify(st));
}

// Lines an edit adds and removes: lines that differ after trimming the common start and end.
const lines = (t) => (t ? t.split("\n") : []);
function diffCount(before, after) {
  const a = lines(before), b = lines(after);
  let i = 0, j = 0;
  while (i < a.length && i < b.length && a[i] === b[i]) i++;
  while (j < a.length - i && j < b.length - i && a[a.length - 1 - j] === b[b.length - 1 - j]) j++;
  return { added: b.length - i - j, removed: a.length - i - j };
}
function editCount(tool, input) {
  if (tool === "Edit") return diffCount(input.old_string, input.new_string);
  if (tool === "MultiEdit") return (input.edits || []).map((e) => diffCount(e.old_string, e.new_string))
    .reduce((x, y) => ({ added: x.added + y.added, removed: x.removed + y.removed }), { added: 0, removed: 0 });
  if (tool === "Write") {
    let old = "";
    try { old = readFileSync(input.file_path, "utf8"); } catch {}
    return diffCount(old, input.content);
  }
  return null;
}

// Plugin settings (userConfig) reach hooks as CLAUDE_PLUGIN_OPTION_*; saved for presence.js,
// which re-reads them, so changes apply without a restart.
function saveOptions() {
  const opt = {};
  for (const [k, v] of Object.entries(process.env)) {
    if (k.startsWith("CLAUDE_PLUGIN_OPTION_")) opt[k.slice(21).toLowerCase()] = v;
  }
  writeFileSync(join(DATA, "options.json"), JSON.stringify(opt));
}

// Start presence.js in the background unless it is already running.
function startPresence() {
  try { process.kill(Number(readFileSync(join(DATA, "presence.pid"), "utf8")), 0); return; } catch {}
  spawn(process.execPath, [join(import.meta.dirname, "presence.js")], { detached: true, stdio: "ignore", windowsHide: true }).unref();
}

let raw = "";
process.stdin.on("data", (d) => (raw += d));
process.stdin.on("end", () => {
  try {
    mkdirSync(DATA, { recursive: true });
    const e = JSON.parse(raw);
    if (e.hook_event_name === "SessionStart") { saveOptions(); startPresence(); }
    if (e.hook_event_name === "UserPromptSubmit") updateStats(DATA, (st) => st.prompts++);
    const edit = e.hook_event_name === "PreToolUse" && editCount(e.tool_name, e.tool_input || {});
    if (edit) updateStats(DATA, (st) => { st.added += edit.added; st.removed += edit.removed; });
    const result = resultFor(e);
    if (result) writeFileSync(join(DATA, "flash.json"), JSON.stringify({ state: result, at: Date.now() }));
    const s = stateFor(e);
    const project = e.cwd ? projectOf(e.cwd) : {};
    const model = e.transcript_path && modelOf(e.transcript_path);
    if (s) writeFileSync(join(DATA, "state.json"), JSON.stringify({ ...s, ...project, ...(model && { model }), at: Date.now() }));
  } catch {}
  process.exit(0);
});
