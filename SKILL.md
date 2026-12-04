---
name: wrapped
description: Make the user's Claude Wrapped, a year-in-review story of their Claude Code usage (hours together, streaks, peak hour, top projects, tools, models, first vs latest prompt, Claude personality) built from local session logs and opened as a tap-through page. Use when the user asks for Claude Wrapped, their year with Claude, Claude stats or recap, "how much did I use Claude this year", or types /wrapped.
---

# Claude Wrapped

Builds a year-in-review story from the Claude Code logs in `~/.claude/projects` on this machine. Nothing leaves the machine: the extractor reads local files and the page is one offline HTML file.

## Steps

1. Pick the year: the current year by default, or the one the user names.
2. Find out what the user pays, which drives the "value multiplier" card. Use what they've said; otherwise ask once: Pro $20, Max 5x $100, Max 20x $200 (default), or API pay-as-you-go (pass `--plan-usd 0` and the multiplier is hidden).
3. Extract the stats. This takes about 30 seconds for a few thousand sessions:
   ```bash
   python3 "<skill-dir>/scripts/extract.py" --year <YEAR> --plan-usd <MONTHLY_USD> --plan-name "<Pro|Max>" --out "<out-dir>/wrapped.json"
   ```
   For `<out-dir>`, use the working directory, or `~/Desktop/claude-wrapped-<YEAR>` if the working directory is a code project the user didn't ask to change.
4. Build the page:
   ```bash
   python3 "<skill-dir>/scripts/build.py" "<out-dir>/wrapped.json" "<out-dir>/claude-wrapped-<YEAR>.html"
   ```
5. Open it: in the Claude desktop app, show it in the browser pane; otherwise run `open` on the file.
6. In chat, give a short teaser of three headline numbers (hours together, API-price value and multiplier, archetype) and say the page has a Save image button for the share card.

## Notes
- **API cost** is what the tokens would cost at API list prices (the `PRICES` table in `extract.py`, as of 2026-11), counting cache writes at the 5-minute rate. It is an equivalent, not a bill.
- **Hours together** counts sittings built from the user's own prompts, so background agents and loops don't inflate it. **Claude hours** adds up Claude's working time across parallel sessions.
- Sessions running in temp folders (SDK or subprocess runs) are skipped. Throwaway desktop sessions are grouped as "Scratch".
- The story cards show real prompt text (first, latest, longest-sitting prompts). The share image shows only numbers, the top project name, the favourite model and the archetype: mention that before the user posts it if the project name is private.
- If no sessions are found for the year, say so and offer the previous year.
