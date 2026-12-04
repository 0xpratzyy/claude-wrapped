#!/usr/bin/env python3
"""Turn a list of claude.ai chats into the stats file the story template reads.

claude.ai keeps no local logs, so in claude.ai the skill has Claude collect the user's
chats with its own past-chats tools and write them to a JSON file first:

  {
    "chats": [{"title": "...", "created_at": "2026-03-14T21:05:00Z", "updated_at": "..."}],
    "topics": [{"topic": "Learning Japanese", "count": 23}],          optional
    "memory": {"lines": ["You're training for a half marathon"],      optional
               "outro": "All year, it was listening."},
    "archetype": {"title": "The Curious One", "line": "..."},          optional
    "quirky_words": [{"word": "...", "count": 12}],                    optional
    "catchphrases": [{"phrase": "...", "count": 9}]                    optional
  }

Usage: chats.py chats.json --year 2026 --tz Asia/Kolkata --out wrapped.json
"""
import argparse, collections, datetime as dt, json, sys

try:
    from zoneinfo import ZoneInfo
except ImportError:  # Python < 3.9
    ZoneInfo = None

MONTHS = 12


def parse_time(s, tz):
    if not s or not isinstance(s, str):
        return None
    s = s.strip().replace("Z", "+00:00")
    try:
        t = dt.datetime.fromisoformat(s)
    except ValueError:
        try:
            t = dt.datetime.strptime(s[:19], "%Y-%m-%dT%H:%M:%S")
        except ValueError:
            return None
    if t.tzinfo is None:
        t = t.replace(tzinfo=dt.timezone.utc)
    return t.astimezone(tz) if tz else t


def hour_label(h):
    return f"{(h % 12) or 12}{'am' if h < 12 else 'pm'}"


def clean_list(items, key, limit):
    out = []
    for it in items or []:
        if isinstance(it, dict) and str(it.get(key, "")).strip():
            out.append({key: str(it[key]).strip()[:60], "count": int(it.get("count") or 0)})
    return out[:limit]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("src")
    ap.add_argument("--year", type=int, default=dt.date.today().year)
    ap.add_argument("--tz", default="", help="IANA time zone, e.g. Asia/Kolkata. Defaults to UTC.")
    ap.add_argument("--out", default="wrapped.json")
    a = ap.parse_args()

    raw = json.load(open(a.src, encoding="utf-8"))
    if isinstance(raw, list):
        raw = {"chats": raw}
    tz = None
    if a.tz and ZoneInfo:
        try:
            tz = ZoneInfo(a.tz)
        except Exception:
            print(f"Unknown time zone {a.tz!r}, using UTC", file=sys.stderr)
    tz = tz or dt.timezone.utc

    seen, chats = set(), []
    for c in raw.get("chats") or []:
        if not isinstance(c, dict):
            continue
        t = parse_time(c.get("created_at"), tz) or parse_time(c.get("updated_at"), tz)
        if not t or t.year != a.year:
            continue
        key = c.get("uuid") or c.get("url") or (c.get("title"), t.isoformat())
        if key in seen:
            continue
        seen.add(key)
        chats.append((t, str(c.get("title") or c.get("name") or "").strip()))
    if not chats:
        sys.exit(f"No chats from {a.year} in {a.src}")
    chats.sort()

    daily = collections.Counter(t.date().isoformat() for t, _ in chats)
    hours = [0] * 24
    weekdays = [0] * 7
    months = [0] * MONTHS
    for t, _ in chats:
        hours[t.hour] += 1
        weekdays[t.weekday()] += 1
        months[t.month - 1] += 1

    days = sorted(dt.date.fromisoformat(d) for d in daily)
    best, run, end, best_end = 0, 0, None, None
    for d in days:
        run = run + 1 if end and (d - end).days == 1 else 1
        end = d
        if run > best:
            best, best_end = run, d

    bd = max(daily, key=lambda d: daily[d])
    sample = next((title for t, title in chats if t.date().isoformat() == bd and title), "")
    peak = max(range(24), key=lambda h: hours[h])
    n = len(chats)
    night = sum(hours[h] for h in (22, 23, 0, 1, 2, 3, 4)) / n
    dawn = sum(hours[h] for h in (5, 6, 7, 8)) / n

    arch = raw.get("archetype") if isinstance(raw.get("archetype"), dict) else {}
    if arch.get("title"):
        archetype = {"key": "custom", "title": str(arch["title"])[:40], "line": str(arch.get("line") or "")[:140]}
    elif night >= 0.3:
        archetype = {"key": "night", "title": "The Night Owl", "line": "Your best ideas show up after dark, and Claude kept the lights on."}
    elif dawn >= 0.2:
        archetype = {"key": "dawn", "title": "The Early Riser", "line": "You were talking to Claude before most people found their coffee."}
    else:
        archetype = {"key": "custom", "title": "The Regular", "line": "Rain or shine, you and Claude had a standing date."}

    mem = raw.get("memory") if isinstance(raw.get("memory"), dict) else {}
    out = {
        "source": "claude.ai",
        "year": a.year,
        "generated_at": dt.datetime.now(tz).strftime("%Y-%m-%dT%H:%M:%S"),
        "totals": {
            "chats": n,
            "active_days": len(days),
            "longest_streak_days": best,
            "streak_end": best_end.isoformat() if best_end else None,
        },
        "hours": hours,
        "peak_hour": peak,
        "peak_hour_label": hour_label(peak),
        "weekdays": weekdays,
        "months": months,
        "daily": dict(sorted(daily.items())),
        "busiest_day": {"date": bd, "hours": daily[bd], "sample": sample[:120]},
        "night_share": round(night, 3),
        "archetype": archetype,
        "topics": clean_list(raw.get("topics"), "topic", 7),
        "memory": {"lines": [str(l).strip()[:90] for l in (mem.get("lines") or []) if str(l).strip()][:4],
                   "outro": str(mem.get("outro") or "")[:110]},
        "quirky_words": clean_list(raw.get("quirky_words"), "word", 8),
        "catchphrases": [{"phrase": p["phrase"], "count": p["count"]} for p in clean_list(raw.get("catchphrases"), "phrase", 3)],
    }
    json.dump(out, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(a.out)


if __name__ == "__main__":
    main()
