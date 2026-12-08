// Pause or resume the Discord card.
//   node ctl.js off        hide until you turn it back on
//   node ctl.js off 2h     hide for 2 hours (also 30m, 1d)
//   node ctl.js on         show again
//   node ctl.js            show the current setting
// In Claude Code, the /presence command runs this script.
import { mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";

const DIR = join(homedir(), ".claude", "cute-discord-card");
const FILE = join(DIR, "pause.json");
const UNITS = { m: 60_000, h: 3_600_000, d: 86_400_000 };
const [cmd = "status", dur] = process.argv.slice(2);

if (cmd === "on") {
  rmSync(FILE, { force: true });
  console.log("Discord card is on.");
} else if (cmd === "off") {
  let until = null;
  if (dur) {
    const m = /^(\d+)([mhd])$/.exec(dur);
    if (!m) { console.log(`Can't read "${dur}". Use a number with m, h or d, such as 30m, 2h or 1d.`); process.exit(1); }
    until = Date.now() + Number(m[1]) * UNITS[m[2]];
  }
  mkdirSync(DIR, { recursive: true });
  writeFileSync(FILE, JSON.stringify({ until }));
  console.log(until
    ? `Discord card is hidden until ${new Date(until).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" })}.`
    : "Discord card is hidden until you run /presence on.");
} else if (cmd === "status") {
  let until;
  try { ({ until } = JSON.parse(readFileSync(FILE, "utf8"))); } catch {}
  if (until === undefined || (until !== null && Date.now() >= until)) console.log("Discord card is on.");
  else console.log(until ? `Discord card is hidden until ${new Date(until).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" })}.` : "Discord card is hidden.");
} else {
  console.log("Use: /presence on, /presence off, /presence off 2h, or /presence");
  process.exit(1);
}
