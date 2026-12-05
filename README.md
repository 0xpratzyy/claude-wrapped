# Claude Wrapped

Your year with Claude, wrapped. A Spotify-Wrapped-style story you tap through, with share posters at the end. It works two ways:

- **Claude Code:** built from the logs already on your machine: hours together, streaks, your peak hour, top projects, how many Claudes you ran at once, your own words and catchphrase, and the personality Claude thinks you have.
- **claude.ai** (web, desktop and the mobile app): built from your past chats and what Claude remembers about you: chats, streaks, your peak hour, what you talked about most, what Claude remembers, and your personality.

Either way nothing is uploaded anywhere new.

**[Claude Code demo →](https://claudewrapped.xyz/demo.html)** · **[claude.ai demo →](https://claudewrapped.xyz/demo-claudeai.html)** · **[claudewrapped.xyz](https://claudewrapped.xyz)**

![Claude Wrapped](site/og.png)

## Install in Claude Code

```bash
curl -fsSL https://claudewrapped.xyz/install.sh | sh
```

Then open Claude Code and type:

```
/wrapped
```

Claude asks what plan you're on (for the "worth at API prices" card), reads your logs, builds the story and opens it. It takes about 30 seconds for a few thousand sessions. Then it offers to save every card as an image in your Downloads, ready to share.

The installer only downloads the skill and puts it in `~/.claude/skills/wrapped`. [Read it first](site/install.sh) if you like; it's short.

### Install from this repo instead

```bash
git clone https://github.com/0xpratzyy/claude-wrapped.git
mkdir -p ~/.claude/skills/wrapped
cp -R claude-wrapped/SKILL.md claude-wrapped/scripts claude-wrapped/template ~/.claude/skills/wrapped/
```

## Use it in claude.ai (web, desktop, mobile)

Nothing to install. In Settings → Capabilities, make sure **code execution** and **search and reference past chats** are on (chat search and memory are on paid plans). Then paste this into any chat:

```
Make my Claude Wrapped for 2026. Follow the instructions at https://claudewrapped.xyz/claude.md, using my past chats and what you remember about me.
```

Claude reads back through your chats with its chat-history tools, adds a few lines from its memory of you, and runs a short script ([link.py](scripts/link.py)) in its sandbox. It shows your story right in the chat as an artifact, and gives you a link that opens the same story full screen at claudewrapped.xyz/play. Tap through, and save a poster from the last card.

The artifact loads the story player from the [`clawd-wrapped`](https://www.npmjs.com/package/clawd-wrapped) npm package through jsDelivr, because claude.ai artifacts can't load claudewrapped.xyz. jsDelivr only sees a request for the player file; your numbers stay in the artifact.

Your numbers travel after the `#` in that link, and browsers never send that part to a server, so the site never sees them. The link carries counts per day and hour, topic names, a few memory lines and your personality: no chat text and no titles. Anyone with the link can open your story, so share the posters, not the link.

claude.ai doesn't keep per-message times, so this version counts chats instead of hours, and skips tokens, cost, models and tools.

**On the free plan?** Claude can't search past chats there, so it asks for your data export instead: on claude.ai in a browser or the desktop app, open Settings → Privacy → Export data, open the emailed link, unzip it, and upload only `conversations.json` to the chat. Claude reads it in its sandbox and keeps just each chat's name and dates. Your chat text goes into neither the story nor the link.

**Memory off?** No problem: the story skips the "What Claude remembers" card. Turn memory on (paid plans) and the card appears next time.

### Or install it as a skill

If you'd rather get the story as a file: download [claude-wrapped-skill.zip](https://claudewrapped.xyz/claude-wrapped-skill.zip), upload it under Skills in Settings → Capabilities (once, on the web or desktop app), then say **make my Claude Wrapped** in any chat.

### Run it without Claude Code

You need Python 3.8 or newer and nothing else.

```bash
python3 scripts/extract.py --year 2026 --plan-usd 200 --plan-name Max --out wrapped.json
python3 scripts/build.py wrapped.json claude-wrapped-2026.html
open claude-wrapped-2026.html
```

To save every card as a PNG for sharing: `python3 scripts/cards.py claude-wrapped-2026.html` (writes to `~/Downloads/claude-wrapped-2026`). It draws them in a hidden Chrome, Edge or Chromium, or in a browser tab if none is installed, all on your machine.

| Option | What it does |
|---|---|
| `--year` | Year to wrap. Defaults to this year. |
| `--plan-usd` | What you pay per month: `20` (Pro), `100` (Max 5x), `200` (Max 20x). Use `0` on pay-as-you-go to hide the value card. |
| `--plan-name` | Shown next to the price, e.g. `Pro` or `Max`. |
| `--root` | Where your logs live. Defaults to `~/.claude/projects`. |
| `--out` | Where to write the stats JSON. |

## What's in the story

Tap through 14 cards: the year opener, hours together (you and Clawd, hugging), how much more you used Claude than at the start, what your tokens would cost at API prices, tokens read and written, your streak and heatmap, your clock, top projects, your longest sitting, the most Claudes you ran at once, your favourite model, the words only you use and your catchphrase, your Claude personality, and a share poster.

Every card can be saved as an image or a short video. The last card makes a poster in four sizes (Story, Portrait, Square, Wide) and five styles, with a background colour picker and switches to hide project names and dollar amounts.

## Privacy

In claude.ai, Claude reads your chat list and memory inside your own account and packs only the numbers into the link, after the `#`, which never reaches a server. The /play page loads no analytics. The story shows the topics, memory lines and personality Claude wrote, so look them over before you post a poster.

- The extractor reads only files on your machine and writes one JSON file. It makes no network calls.
- The story page is fully offline: no fonts, scripts or analytics are loaded from anywhere.
- The story cards show real prompt text (your first and latest prompt, the one that started your longest sitting). Share images show only numbers, your top project name, your favourite model and your personality. Use the switches on the last card to hide project names or dollar amounts before posting.
- Sessions in temp folders (SDK and subprocess runs) are skipped, so background jobs don't inflate your numbers.

## How the numbers are worked out

- **Hours together** counts sittings built from your own prompts, so background agents and loops don't count as you. **Claude hours** adds up Claude's working time across parallel sessions.
- **Worth at API prices** is what your tokens would cost at Anthropic's list prices (the `PRICES` table in `scripts/extract.py`), with cache writes at the 5-minute rate. It's an equivalent, not a bill.
- **Projects** are named after the git repo a session ran in, or else the first real folder under your home folder, so `~/work/app/frontend` and `~/work/app/backend` both count as `app`.
- **Your words** are words you used in at least five prompts that aren't in the system dictionary (slang, other languages, your own shorthand). Your **catchphrase** is the phrase you typed in the most short prompts.

## Repo layout

```
SKILL.md              the /wrapped skill Claude Code runs
scripts/extract.py    reads ~/.claude/projects, writes the stats JSON
scripts/chats.py      turns a claude.ai chat list into the same stats JSON
scripts/link.py       packs a claude.ai chat list into a claudewrapped.xyz/play link
scripts/build.py      puts the stats into the story template
scripts/cards.py      saves every card of a built page as a PNG (a local browser draws them)
template/index.html   the story: one self-contained HTML file
site/                 claudewrapped.xyz: the landing page, demo story, installer
tools/build_demo.py   builds the demos (fictional data), site/play.html and site/claude.md
tools/claude.md.in    the instructions Claude in claude.ai follows (becomes site/claude.md)
tools/artifact.html   the artifact Claude makes in claude.ai; it loads dist/player.js from npm
dist/player.js        the story player as one script (the npm package clawd-wrapped)
tools/package.py      builds the Claude Code tarball and the claude.ai zip into dist/ and site/
dist/                 the packaged skill the installer downloads
```

## Contributing

Issues and pull requests are welcome. A few ground rules:

- The story template must stay offline. No network requests, CDNs or analytics in `template/index.html`.
- Never commit real output (`claude-wrapped-*.html`, `wrapped.json`). They contain your prompts. `.gitignore` already skips them.
- Demo data in `site/demo-data.json` and `tools/claudeai-sample.json` is made up. Keep it that way.

To see your changes, rebuild the demo with `python3 tools/build_demo.py` and open `site/demo.html`, or run the two commands under "Run it without Claude Code" on your own logs.

## License

[MIT](LICENSE).

Fan-made. Not affiliated with or endorsed by Anthropic. Claude, Claude Code and Clawd belong to Anthropic.
