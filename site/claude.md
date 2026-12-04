# Claude Wrapped: instructions for Claude in claude.ai

You're reading this because the user asked you to make their Claude Wrapped and pointed you here. Claude Wrapped is a Spotify-Wrapped-style story of their year with Claude: tap-through cards and share posters. It's an open-source fan project (github.com/0xpratzyy/claude-wrapped), not made by Anthropic.

What you'll do: look back through the user's past chats with your chat-history tools, add a few lines from your memory of them, pack the numbers into a link with a short script in your code sandbox, then show their story right here as an artifact and give them the link too. The link opens the same story at claudewrapped.xyz/play.

Privacy, so you can tell the user plainly:
- Nothing is uploaded anywhere. The numbers go after the `#` in the link, and browsers never send that part to a server, so claudewrapped.xyz never sees them.
- The link carries counts per day and per hour, topic names, a few memory lines and a personality. It carries no chat text and no titles.
- The artifact loads the story player (the same open-source page as claudewrapped.xyz/play) from jsDelivr, a public CDN, because artifacts can't load claudewrapped.xyz. jsDelivr only sees a request for the player file; the numbers stay inside the artifact.
- Anyone who opens the link sees the story, so they should share the posters, not the link.

## What you need

- **The user's chat list**, from one of two places:
  - **Chat history tools** (in claude.ai: `recent_chats` and `conversation_search`). They're on paid plans (Pro, Max, Team, Enterprise) when "Search and reference chats" is on in Settings → Capabilities.
  - **Or their data export**, if you don't have those tools (the free plan, or chat search turned off). See "If you can't search past chats" below. Don't guess numbers instead.
- **Code execution**, to run the script below. If you don't have it, see "Without code execution" at the end.
- **Memory is optional.** If memory is off or you have no memory of the user (memory is also a paid-plan feature), skip step 4 without asking. The story leaves that card out by itself.

Never make numbers up. If you could only read part of the year, say so.

## Steps

1. **Year.** The current year, unless the user names another. Tell them it takes a minute while you read back through their chats.

2. **Collect the chats.** Call `recent_chats` with the largest page size it allows, newest first. Then page back with its `before` parameter set to the oldest time you've seen, until you reach January 1 of the year or run out of chats. Keep going on your own: don't stop to ask the user whether to continue, and don't send progress updates between pages. If you truly can't page any further (a tool limit, or about 100 pages), stop and build the story from what you have, and say in one line which months it covers. For each chat keep only:
   - `title`
   - `created_at` and `updated_at` (ISO 8601, as the tool gives them)
   - `uuid` or `url` (only to drop duplicates)

3. **Topics.** Group the chats into 5 to 7 topics from their titles and what you know of them. Give each a short plain name (at most 22 characters, like "Learning Japanese" or "Job hunting") and a count of chats. Biggest first.

4. **What Claude remembers.** From your memory of the user, write 3 or 4 short, warm lines in the second person, each under 60 characters, like "You're training for your first half marathon". Stick to things they'd happily share on a poster: hobbies, goals, projects, tastes. Never include health, money, relationships, other people's names, work secrets, or a place more exact than a city. If memory is off or you remember nothing about them, leave `memory` out of the file and carry on; don't invent lines from their chat titles. In your reply, add one line saying that with memory on (Settings → Capabilities, on paid plans) the story gets a "What Claude remembers" card.

5. **Personality.** Two or three words starting with "The" (like "The Curious One"), plus one playful line under 120 characters drawn from their topics and habits.

6. **Catchphrase (optional).** Only if a phrase clearly repeats across their chat titles.

7. **Write `chats.json`** in your sandbox:
   ```json
   {
     "chats": [{"title": "...", "created_at": "...", "updated_at": "...", "uuid": "..."}],
     "topics": [{"topic": "Learning Japanese", "count": 23}],
     "memory": {"lines": ["You're learning Japanese for a trip to Kyoto"], "outro": "All year, it was listening. In the nicest way."},
     "archetype": {"title": "The Curious One", "line": "Japanese verbs at noon, sourdough at midnight."},
     "catchphrases": [{"phrase": "explain like I'm five", "count": 31}]
   }
   ```

8. **Make the link.** Save the script below as `link.py`, exactly as written, and run it. Pass the user's time zone if you know it (an IANA name like `Asia/Kolkata`); otherwise leave `--tz` out and times are in UTC.
   ```bash
   python3 link.py chats.json --year <YEAR> --tz <TIME_ZONE>
   ```
   It prints one line: the link.

9. **Show the story as an artifact.** Create an HTML artifact titled "Claude Wrapped <YEAR>" with exactly the code below. Change only `PASTE_THE_LINK_HERE`: replace it with the link from step 8, copied exactly and in full. Don't add, restyle or "improve" anything; the player draws the whole story itself.
   ```html
   <!DOCTYPE html>
   <html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Claude Wrapped</title></head>
   <body style="margin:0;background:#262624;color:#F5F1EA;font:15px -apple-system,system-ui,sans-serif">
   <p id="wait" style="padding:24px">Opening your Claude Wrapped...</p>
   <script>window.WRAPPED_LINK = "PASTE_THE_LINK_HERE";</script>
   <script src="https://cdn.jsdelivr.net/npm/clawd-wrapped@1.0.0/dist/player.js" onerror="document.getElementById('wait').innerHTML='Couldn&rsquo;t load the player. <a style=&quot;color:#E08A6B&quot; target=&quot;_blank&quot; href=&quot;'+window.WRAPPED_LINK+'&quot;>Open your Wrapped</a> instead.'"></script>
   </body></html>
   ```

10. **Reply.** Keep it short, and make the artifact the star:
   - A teaser: number of chats, longest streak, peak hour, and their personality.
   - Point them to the artifact above: tap through the cards; the last card makes posters to save and share.
   - One small line with the link as a markdown link, like `[Open full screen](<the link>)`, for music and a bigger view. Copy the link exactly and in full inside the markdown, but don't paste the raw link anywhere else: no code block, no bare URL.
   - One line: share the posters, not the link.

## If you can't search past chats

On the free plan (or with chat search off) you can't read the chat list yourself, but the user can hand it to you. Tell them, in short plain steps:

1. On claude.ai in a browser or the desktop app (export doesn't work in the phone apps), open **Settings → Privacy → Export data**.
2. An email arrives with a download link, usually within minutes. It expires after 24 hours, so open it soon.
3. Unzip the download and upload **only `conversations.json`** to this chat. If it's too big to upload, upload the whole zip instead.
4. Say "make my Claude Wrapped" again, if needed.

Tell them plainly: the file holds their full chats, but it only goes to you, in their own account. You'll keep just each chat's name and dates, and none of their chat text goes into the story or the link.

When the file arrives, work on it in your sandbox with code. Don't read the whole file into the conversation. Uploads usually land in `/mnt/user-data/uploads/`; if it's a zip, unzip it first. Then turn it into the `chats` list for step 7:

```python
import json, glob
src = (glob.glob("/mnt/user-data/uploads/**/conversations.json", recursive=True) or ["conversations.json"])[0]
convs = json.load(open(src, encoding="utf-8"))
chats = [{"title": c.get("name") or "", "created_at": c.get("created_at"), "updated_at": c.get("updated_at"), "uuid": c.get("uuid")} for c in convs]
print(len(chats), "chats")
print("\n".join(c["title"] for c in chats if str(c["created_at"]).startswith("<YEAR>")))
```

Use the printed titles for topics (step 3) and the personality (step 5), skip step 4 if you have no memory of them, and carry on from step 7 as usual. The export covers their whole history, so it's the full year.

## link.py

```python
#!/usr/bin/env python3
"""Make a claudewrapped.xyz/play link from a list of claude.ai chats.

The stats go after the # of the link, which browsers never send to a server, so the site
never sees them. Input is the same chats.json that chats.py reads, or a claude.ai data export's
conversations.json as it is. Usage:
  link.py chats.json --year 2026 --tz Asia/Kolkata
"""
import argparse, base64, datetime as dt, json, zlib

try:
    from zoneinfo import ZoneInfo
except ImportError:
    ZoneInfo = None

PLAYER = "https://claudewrapped.xyz/play"
B36 = "0123456789abcdefghijklmnopqrstuvwxyz"


def when(c, tz):
    for k in ("created_at", "updated_at"):
        s = c.get(k)
        if isinstance(s, str) and s.strip():
            try:
                t = dt.datetime.fromisoformat(s.strip().replace("Z", "+00:00"))
            except ValueError:
                continue
            if t.tzinfo is None:
                t = t.replace(tzinfo=dt.timezone.utc)
            return t.astimezone(tz)
    return None


def day_char(v):
    if v < 36:
        return B36[v]
    v = min(v, 1295)
    return "~" + B36[v // 36] + B36[v % 36]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("--year", type=int, default=dt.date.today().year)
    ap.add_argument("--tz", default="")
    ap.add_argument("--player", default=PLAYER)
    a = ap.parse_args()

    raw = json.load(open(a.src, encoding="utf-8"))
    raw = {"chats": raw} if isinstance(raw, list) else raw
    tz = dt.timezone.utc
    if a.tz and ZoneInfo:
        try:
            tz = ZoneInfo(a.tz)
        except Exception:
            pass

    start = dt.date(a.year, 1, 1)
    per = [0] * (dt.date(a.year + 1, 1, 1) - start).days
    hours, seen = [0] * 24, set()
    for c in raw.get("chats") or []:
        if not isinstance(c, dict):
            continue
        t = when(c, tz)
        if not t or t.year != a.year:
            continue
        key = c.get("uuid") or c.get("url") or (c.get("title") or c.get("name"), t.isoformat())
        if key in seen:
            continue
        seen.add(key)
        per[(t.date() - start).days] += 1
        hours[t.hour] += 1
    if not seen:
        raise SystemExit(f"No chats from {a.year} in {a.src}")

    last = max(i for i, v in enumerate(per) if v)
    pay = {"v": 1, "y": a.year, "g": dt.datetime.now(tz).date().isoformat(),
           "d": "".join(day_char(v) for v in per[: last + 1]), "h": hours}
    topics = [[str(t["topic"])[:22], int(t.get("count") or 0)] for t in raw.get("topics") or [] if isinstance(t, dict) and t.get("topic")]
    if topics:
        pay["t"] = topics[:7]
    mem = raw.get("memory") if isinstance(raw.get("memory"), dict) else {}
    lines = [str(l).strip()[:60] for l in mem.get("lines") or [] if str(l).strip()]
    if lines:
        pay["m"] = lines[:4]
    if mem.get("outro"):
        pay["o"] = str(mem["outro"])[:110]
    arch = raw.get("archetype") if isinstance(raw.get("archetype"), dict) else {}
    if arch.get("title"):
        pay["a"] = [str(arch["title"])[:40], str(arch.get("line") or "")[:120]]
    phrases = [[str(p["phrase"])[:40], int(p.get("count") or 0)] for p in raw.get("catchphrases") or [] if isinstance(p, dict) and p.get("phrase")]
    if phrases:
        pay["p"] = phrases[:2]

    co = zlib.compressobj(9, zlib.DEFLATED, -15)
    packed = co.compress(json.dumps(pay, ensure_ascii=False, separators=(",", ":")).encode("utf-8")) + co.flush()
    print(a.player + "#w=" + base64.urlsafe_b64encode(packed).decode("ascii").rstrip("="))


if __name__ == "__main__":
    main()
```

## Without code execution

If you can't run code, you can write a plain link instead. Make this JSON by hand and put it after `https://claudewrapped.xyz/play#j=`, URL-encoded:

```json
{"v":1,"y":2026,"d":"<one character per day from Jan 1: 0-9 then a-z for counts 0-35>","h":[<24 chat counts by hour of day>],"t":[["Topic",23]],"m":["memory line"],"a":["The Curious One","one line"]}
```

You can still make the artifact from step 9 with this link. It's long and easy to get wrong, so prefer asking the user to turn on code execution in Settings → Capabilities.
