<p align="center">
  <img src="assets/banner.gif" alt="vibecard: your Claude Code vibe, live on your Discord profile" width="100%">
</p>

<p align="center">
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-a78bfa"></a>
  <img alt="Claude Code plugin" src="https://img.shields.io/badge/Claude%20Code-plugin-f48fb1">
  <img alt="macOS, Linux, Windows" src="https://img.shields.io/badge/macOS%20%C2%B7%20Linux%20%C2%B7%20Windows-ok-23a55a">
  <img alt="No setup" src="https://img.shields.io/badge/setup-none-5865f2">
</p>

# vibecard-discord

A cute Claude Code plugin that shows what Claude is doing on your Discord profile, with animated pixel Clawd GIFs. Unofficial: not affiliated with Anthropic or Discord.

- 🎮 **Live states**: thinking, editing `app.ts`, running tests, searching the web…
- 🎉 **Reactions**: tests passed, shipped it, squashing a bug
- 📊 **Daily stats**: prompts, lines changed, your day streak
- ☕ **Moods**: coffee break when idle, a sleepy card after midnight
- 🔒 **Private folders** and a `/presence off` pause switch
- ✨ **No setup**: no Discord app, no tokens, no npm install

## Install

You need the Discord desktop app running on the same computer, and Node.js 18+. In Claude Code:

```
/plugin marketplace add iprashantraj/vibecard-discord
/plugin install vibecard-discord@vibecard-discord
```

Restart Claude Code. The card appears with your next session and goes away when Claude Code closes. No Discord setup is needed. It works on macOS, Linux and Windows.

## What the card shows

| Claude is... | Card says |
| --- | --- |
| waiting for you | Waiting for the next prompt (after midnight: Coding at 2 AM 🌙) |
| working on your prompt | Thinking… |
| editing a file | Editing `<file name>` |
| reading or searching code | Reading the code |
| running a command / tests / git | Running commands / Running tests / Doing git things |
| searching the web / running a subagent | Searching the web / Working with a subagent |
| just finished a command | Tests passed ✅ / Tests failed… this is fine 🔥 / Shipped it 🚀 / Squashing a bug 🐛 (for 20 s) |
| idle 5 min / 30 min | Coffee break ☕ / Dozing off… |

The second line rotates every 15 seconds through the project and branch, the model (`Using Opus 5.5`), prompts today, lines Claude changed today, your streak of days in a row, and a note after midnight.

## Settings

Run `/plugin configure vibecard-discord@vibecard-discord`:

- **Private folders**: comma-separated folders (`~/work/client-app`) or project names. They show as "a private project", with no branch or file names.
- **Button label / Button link**: a link button on your card, such as your GitHub profile. Others see it; Discord hides it on your own card.
- **Waiting image**: your own public PNG or GIF for the waiting state.
- **Discord application ID**: only to use your own Discord application.

## Pausing

Type these in Claude Code:

- `/presence off`: hide the card until you turn it back on
- `/presence off 2h`: hide it for 2 hours (also `30m`, `1d`)
- `/presence on`: show it again
- `/presence`: show the current setting

## Privacy

The card never shows your code, prompts or Claude's answers. It does show project, branch and file names, when and how long you work, and your daily counts, to anyone who can see your profile. Hide projects with **Private folders**, or pause the card.

## How it works

Hooks run `scripts/hook.js` on Claude Code events. It records the current state in `~/.claude/vibecard-discord/` and starts `presence.js`, which sends the card to the Discord desktop app over Discord's local connection (Rich Presence). Nothing is hosted; the GIFs load from GitHub.

## Uninstall

```
/plugin uninstall vibecard-discord@vibecard-discord
```

Then delete `~/.claude/vibecard-discord/` if you want to remove your saved stats.

## Credits

Animated Clawd GIFs from [clawd-400](https://github.com/khiqwq/clawd-400) by khiqwq (CC BY 4.0), loaded from GitHub. The banner's DJ Clawd is `041_dj_deck` from the same set. Clawd and Claude are Anthropic's; this plugin is fan-made and unofficial. Discord is a trademark of Discord Inc.

## License

MIT
