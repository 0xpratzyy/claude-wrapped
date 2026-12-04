#!/usr/bin/env python3
"""Claude Wrapped: read local Claude Code session logs and write a stats JSON.

Usage: extract.py [--year 2026] [--out wrapped.json] [--root ~/.claude/projects]
Reads only files on this machine and writes one JSON file. Nothing is sent anywhere.
"""
import argparse, collections, datetime as dt, json, os, re, sys
from concurrent.futures import ProcessPoolExecutor

# Tool and product names that are in no dictionary but are nobody's slang.
TECH = set("""api apis url urls json yaml html css npm npx git github repo repos env cli ui ux sdk mcp llm llms ai gpt claude
anthropic openai codex opus sonnet haiku fable mac macos ios iphone ipad android chrome safari app apps png jpg jpeg svg gif mp mov
pdf csv sql postgres supabase vercel cloudflare wrangler posthog stripe figma notion slack linear jira react nextjs nodejs typescript
javascript python swift xcode remotion tailwind vite webpack docker localhost dev prod config todo todos async params repo ok uuid
http https www dns cdn backend frontend fullstack signup login onboarding dashboard webhook webhooks oauth ssh tts stt ffmpeg yt dlp
gemini whisper elevenlabs youtube tiktok instagram twitter linkedin reddit google gmail pr prs ci tsx jsx md lol etc""".split())
# Words too common to make a phrase on their own.
FILLER = set("""a an the i you we it is are was be to of in on for and or but so this that these those my me your our with as at
by from if not no do does did can could should would will just also all any some what how why when where which who there here
then than now please pls lets let's let can't don't it's i'm its make get got go use using want need see like one more much very
really ok okay yes yeah""".split())
SKIP_CWD = ("/private/var/folders", "/var/folders", "/tmp", "/private/tmp")
IDLE_GAP = 20 * 60  # Claude activity: a longer gap is a break
PRESENCE_GAP = 30 * 60  # your prompts closer than this are one sitting
TAIL = 5 * 60  # time to read the last reply of a sitting
SKIP_PROMPT = ("<", "Caveat:", "[Request interrupted", "This session is being continued",
               "Please continue the conversation", "[Artifact comment")


HOME = os.path.expanduser("~")
# Folders people keep projects in, not projects themselves.
CONTAINERS = {"code", "src", "dev", "projects", "repos", "repositories", "work", "workspace", "github",
              "git", "developer", "sites", "documents", "desktop", "downloads", "personal", "clients"}
_PROJ = {}


def _git_root(path):
    p = path
    while p and p != "/" and p != HOME:
        if os.path.exists(os.path.join(p, ".git")):
            return p
        p = os.path.dirname(p)
    return None


def project_name(cwd):
    """Name the project a session ran in: the git repo, else the first real folder under home."""
    if not cwd or cwd.startswith(SKIP_CWD):
        return None
    if cwd in _PROJ:
        return _PROJ[cwd]
    if "/scratch-workspaces/" in cwd:
        name = "Scratch"
    else:
        path = re.split(r"/\.claude/worktrees/|/\.worktrees/", cwd)[0].rstrip("/") or "/"
        root = _git_root(path)
        if root:
            name = os.path.basename(root)
        elif path == HOME:
            name = "~"
        elif path.startswith(HOME + "/"):
            parts = path[len(HOME) + 1:].split("/")
            if parts[0] == "Library" and len(parts) >= 3 and parts[1] == "Application Support":
                name = parts[2]  # an app's data folder: name it after the app
            else:
                name = next((x for x in parts if x.lower() not in CONTAINERS), parts[-1])
        else:
            name = os.path.basename(path) or path
    _PROJ[cwd] = name
    return name


def prompt_text(content):
    if isinstance(content, str):
        t = content
    elif isinstance(content, list):
        if any(isinstance(c, dict) and c.get("type") == "tool_result" for c in content):
            return None
        t = " ".join(c.get("text", "") for c in content if isinstance(c, dict) and c.get("type") == "text")
    else:
        return None
    t = t.strip()
    if not t or t.startswith(SKIP_PROMPT):
        return None
    return t


def parse_ts(s):
    try:
        return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone().timestamp()
    except Exception:
        return None


def nlines(s):
    s = str(s or "")
    return s.count("\n") + 1 if s else 0


def scan(args):
    """Return records keyed by stable ids so duplicates across files and stream chunks collapse."""
    path, y0, y1 = args
    events, prompts, usage, tools = {}, {}, {}, {}
    try:
        fh = open(path, "r", errors="ignore")
    except OSError:
        return events, prompts, usage, tools
    with fh:
        for line in fh:
            if '"type":"user"' not in line and '"type":"assistant"' not in line:
                continue
            try:
                d = json.loads(line)
            except Exception:
                continue
            t = d.get("type")
            if t not in ("user", "assistant"):
                continue
            ts = parse_ts(d.get("timestamp", ""))
            if ts is None or not (y0 <= ts < y1):
                continue
            proj = project_name(d.get("cwd"))
            if proj is None:
                continue
            sid = d.get("sessionId") or path
            uid = d.get("uuid") or f"{path}:{ts}"
            events[uid] = (ts, sid, proj)
            msg = d.get("message") or {}
            if t == "user":
                if d.get("isSidechain") or d.get("isMeta") or d.get("isCompactSummary"):
                    continue
                p = prompt_text(msg.get("content"))
                if p:
                    prompts[uid] = (ts, p[:280], len(p), proj, sid)
                continue
            mid = msg.get("id")
            u = msg.get("usage") or {}
            m = msg.get("model")
            if mid and m and not m.startswith("<"):
                usage[mid] = (m, u.get("input_tokens") or 0, u.get("output_tokens") or 0,
                              u.get("cache_creation_input_tokens") or 0, u.get("cache_read_input_tokens") or 0)
            for c in msg.get("content") or []:
                if not isinstance(c, dict) or c.get("type") != "tool_use":
                    continue
                name = c.get("name", "?")
                if name.startswith("mcp__"):
                    parts = name.split("__")
                    name = "mcp:" + (parts[1] if len(parts) > 1 else "?")
                inp = c.get("input") or {}
                add = rem = 0
                f = None
                if name == "Edit":
                    add, rem, f = nlines(inp.get("new_string")), nlines(inp.get("old_string")), inp.get("file_path")
                elif name == "MultiEdit":
                    for e in inp.get("edits") or []:
                        add += nlines(e.get("new_string")); rem += nlines(e.get("old_string"))
                    f = inp.get("file_path")
                elif name == "Write":
                    add, f = nlines(inp.get("content")), inp.get("file_path")
                tools[c.get("id") or f"{uid}:{name}"] = (name, add, rem, f, ts)
    return events, prompts, usage, tools


def runs(times, gap=IDLE_GAP):
    """Split sorted timestamps into (start, end) runs where consecutive gaps <= gap."""
    out = []
    for x in times:
        if out and x - out[-1][1] <= gap:
            out[-1][1] = x
        else:
            out.append([x, x])
    return out


# API list prices, USD per million tokens: (input, output, cache read). Cache writes bill at 1.25x input (5-minute TTL).
# Source: Claude API pricing as of 2026-11. Update here when prices change.
PRICES = {
    "claude-fable-5-2": (8, 40, 0.20), "claude-mythos-5-2": (8, 40, 0.20),
    "claude-fable-5-1": (10, 50, 0.25), "claude-mythos-5-1": (10, 50, 0.25),
    "claude-fable-5": (10, 50, 1.00), "claude-mythos-5": (10, 50, 1.00),
    "claude-opus-5-5": (4, 20, 0.20),
    "claude-opus-5": (5, 25, 0.50), "claude-opus-4-8": (5, 25, 0.50), "claude-opus-4-7": (5, 25, 0.50),
    "claude-opus-4-6": (5, 25, 0.50), "claude-opus-4-5": (5, 25, 0.50),
    "claude-sonnet-5-5": (2, 10, 0.10), "claude-sonnet-5": (2, 10, 0.20),
    "claude-sonnet-4-6": (3, 15, 0.30), "claude-sonnet-4-5": (3, 15, 0.30),
    "claude-haiku-5-5": (0.10, 0.50, 0.01), "claude-haiku-4-5": (1, 5, 0.10),
}
FAMILY = {"fable": (8, 40, 0.20), "mythos": (8, 40, 0.20), "opus": (5, 25, 0.50), "sonnet": (3, 15, 0.30), "haiku": (1, 5, 0.10)}


def price_for(model):
    m = re.sub(r"-\d{8}$|\[.*\]$", "", model)
    if m in PRICES:
        return PRICES[m]
    for fam, pr in FAMILY.items():
        if fam in m:
            return pr
    return None


def hour_label(h):
    return f"{(h % 12) or 12}{'am' if h < 12 else 'pm'}"


ARCHETYPES = {
    "night": ("The Night Owl", "Your best ideas show up after dark, and Claude kept the lights on."),
    "dawn": ("The Early Riser", "You were shipping before most people found their coffee."),
    "conductor": ("The Conductor", "You didn't just write code. You ran an orchestra of agents."),
    "builder": ("The Builder", "Edits, writes, more edits. You came here to make things."),
    "explorer": ("The Explorer", "You read, searched and poked at everything before you touched it."),
    "operator": ("The Operator", "The terminal is your instrument, and you played it all year."),
    "polymath": ("The Polymath", "So many projects, so little overlap. Curiosity is the strategy."),
    "marathoner": ("The Marathoner", "Long sittings, deep focus. You go all the way down."),
}


def _cost_block(model_cost, unpriced, months, a, tok):
    api = sum(model_cost.values())
    active_months = sum(1 for h in months if h > 0) or 1
    paid = a.plan_usd * active_months
    return {
        "api_usd": round(api, 2),
        "by_model": [{"name": n, "usd": round(c, 2)} for n, c in model_cost.most_common(6)],
        "plan_name": a.plan_name, "plan_usd_month": a.plan_usd, "active_months": active_months,
        "paid_usd": round(paid, 2),
        "multiplier": round(api / paid, 1) if paid else None,
        "per_day_usd": round(api / 365, 2),
        "unpriced_replies": unpriced,
        "note": "API list price equivalent. Cache writes counted at the 5-minute rate (1.25x input).",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--year", type=int, default=dt.date.today().year)
    ap.add_argument("--root", default=os.path.expanduser("~/.claude/projects"))
    ap.add_argument("--out", default="wrapped.json")
    ap.add_argument("--plan-usd", type=float, default=200.0, help="what you pay per month for Claude (default: Max 20x, $200)")
    ap.add_argument("--plan-name", default="Max")
    a = ap.parse_args()

    y0 = dt.datetime(a.year, 1, 1).timestamp()
    y1 = dt.datetime(a.year + 1, 1, 1).timestamp()
    py0 = dt.datetime(a.year - 1, 1, 1).timestamp()
    files, pfiles = [], []
    for dp, _, fns in os.walk(a.root):
        for fn in fns:
            if fn.endswith(".jsonl"):
                p = os.path.join(dp, fn)
                try:
                    mt = os.path.getmtime(p)
                    if mt >= y0:
                        files.append(p)
                    if mt >= py0:
                        pfiles.append(p)
                except OSError:
                    pass
    print(f"Reading {len(files)} session logs…", file=sys.stderr)

    events, prompts, usage, tools = {}, {}, {}, {}
    with ProcessPoolExecutor() as ex:
        for e, p, u, t in ex.map(scan, [(f, y0, y1) for f in files], chunksize=8):
            events.update(e); prompts.update(p); usage.update(u); tools.update(t)

        # Last year, for the growth card: only your prompts and tokens, counted the same way.
        pp, pu = {}, {}
        for e, p, u, t in ex.map(scan, [(f, py0, y0) for f in pfiles], chunksize=8):
            pp.update(p); pu.update(u)
    prev_year = None
    if pp:
        pt = sorted({p[0] for p in pp.values()})
        pwall = sum(e + TAIL - s for s, e in runs(pt, PRESENCE_GAP))
        ptok = sum(sum(x for x in t if isinstance(x, int)) for m, *t in pu.values())
        prev_year = {"year": a.year - 1, "hours_together": round(pwall / 3600, 1), "prompts": len(pp), "tokens_total": ptok}

    live_sessions = {p[4] for p in prompts.values()}
    if not live_sessions:
        sys.exit(f"No Claude Code sessions with prompts found for {a.year}.")
    evs = [v for v in events.values() if v[1] in live_sessions]

    # Your time: built from your own prompts only (background agents and loops don't count).
    # Prompts less than PRESENCE_GAP apart are one sitting; each sitting gets a short tail for reading the reply.
    ptimes = sorted({p[0] for p in prompts.values()})
    sittings = runs(ptimes, PRESENCE_GAP)
    hours = [0.0] * 24; weekdays = [0.0] * 7; months = [0.0] * 12
    daily = collections.Counter()
    wall = 0.0
    for s, e in sittings:
        e += TAIL
        wall += e - s
        x = s
        while x < e:
            step = min(60.0, e - x)
            d = dt.datetime.fromtimestamp(x)
            h = step / 3600
            hours[d.hour] += h; weekdays[d.weekday()] += h; months[d.month - 1] += h
            daily[d.date().isoformat()] += h
            x += step
    focus = max(sittings, key=lambda r: r[1] - r[0])

    # Session time (what Claude spent): per-session, summed. Parallel work makes this bigger than wall time.
    by_sess = collections.defaultdict(list); sess_proj = {}
    for ts, sid, proj in evs:
        by_sess[sid].append(ts); sess_proj[sid] = proj
    proj_time, proj_sessions = collections.Counter(), collections.Counter()
    claude_time = 0.0
    for sid, ts in by_sess.items():
        ts.sort()
        s = sum(r[1] - r[0] for r in runs(ts))
        claude_time += s
        proj_time[sess_proj[sid]] += s / 3600
        proj_sessions[sess_proj[sid]] += 1

    # Peak concurrency: most sessions active in the same 10-minute window.
    buckets = collections.defaultdict(set)
    for ts, sid, _ in evs:
        buckets[int(ts // 600)].add(sid)
    peak_bucket, peak_set = max(buckets.items(), key=lambda kv: len(kv[1]))

    for ts, *_ in prompts.values():
        daily.setdefault(dt.date.fromtimestamp(ts).isoformat(), 0.0)
    days = sorted(daily)
    best = cur = 0; prev = None; streak_end = None
    for d in days:
        dd = dt.date.fromisoformat(d)
        cur = cur + 1 if prev and (dd - prev).days == 1 else 1
        if cur > best:
            best, streak_end = cur, dd
        prev = dd
    busiest_day, busiest_hours = max(daily.items(), key=lambda kv: kv[1])

    plist = sorted(prompts.values())
    busiest_prompts = [p for p in plist if dt.date.fromtimestamp(p[0]).isoformat() == busiest_day]
    focus_prompts = [p for p in plist if focus[0] <= p[0] <= focus[1]]

    tool_counts = collections.Counter(v[0] for v in tools.values())
    lines_added = sum(v[1] for v in tools.values())
    lines_removed = sum(v[2] for v in tools.values())
    files_touched = len({v[3] for v in tools.values() if v[3]})
    subagents = tool_counts["Agent"] + tool_counts["Task"]

    models = collections.Counter(); tok = [0, 0, 0, 0]
    model_cost = collections.Counter(); unpriced = 0
    for m, *t in usage.values():
        models[m] += 1
        pr = price_for(m)
        if pr:
            i_, o_, cw, cr = (x if isinstance(x, int) else 0 for x in t)
            model_cost[m] += (i_ * pr[0] + o_ * pr[1] + cw * pr[0] * 1.25 + cr * pr[2]) / 1e6
        else:
            unpriced += 1
        for i, v in enumerate(t):
            tok[i] += v if isinstance(v, int) else 0

    tot_h = sum(hours) or 1e-9
    night = sum(hours[h] for h in (22, 23, 0, 1, 2, 3, 4)) / tot_h
    dawn = sum(hours[h] for h in (5, 6, 7, 8)) / tot_h
    tt = sum(tool_counts.values()) or 1
    edit = sum(tool_counts[k] for k in ("Edit", "Write", "MultiEdit", "NotebookEdit")) / tt
    read = sum(tool_counts[k] for k in ("Read", "Grep", "Glob", "WebSearch", "WebFetch")) / tt
    bash = tool_counts["Bash"] / tt
    scores = {
        "night": night / 0.30, "dawn": dawn / 0.25,
        "conductor": (subagents / len(live_sessions)) / 4,
        "builder": edit / 0.30, "explorer": read / 0.40, "operator": bash / 0.55,
        "polymath": len(proj_time) / 50,
        "marathoner": ((focus[1] - focus[0]) / 3600) / 8,
    }
    arch = max(scores, key=scores.get)

    word_re = re.compile(r"[a-zA-Z']{4,}")
    stop = set("""this that with from have what your will make just like into they them then than when were been also there their
    about would could should which where while some more only want need please lets let's dont don't can't it's i'm ive here help
    using used does done each very much okay sure yeah thanks thank going doing other these those know think after before because
    still check file files code something https http www com every there's thats that's same again right now well""".split())
    words = collections.Counter(w.lower() for p in plist for w in word_re.findall(p[1]) if w.lower() not in stop)

    # Words that are yours: used often, in no dictionary (slang, Hinglish, your own shorthand).
    def dict_words():
        for f in ("/usr/share/dict/words", "/usr/dict/words"):
            try:
                with open(f, encoding="utf-8", errors="ignore") as fh:
                    return {w.strip().lower() for w in fh}
            except OSError:
                pass
        return None
    english = dict_words()
    quirky = []
    if english:
        proj_words = {w.lower() for n in proj_time for w in re.split(r"[^A-Za-z]+", str(n)) if w}
        clean = [re.sub(r"\S*[/\\._@#=<>{}()\[\]`]\S*", " ", p[1]) for p in plist]  # drop paths, code, urls
        in_prompts = collections.Counter()
        for t in clean:
            for w in set(re.findall(r"(?<![A-Za-z])[a-z]{3,}(?![A-Za-z])", t)):
                in_prompts[w] += 1
        for w, n in in_prompts.most_common(400):
            base = w[:-1] if w.endswith("s") else w
            if n < 5 or w in english or base in english or w in stop or w in proj_words or w in TECH:
                continue
            quirky.append({"word": w, "count": n})
            if len(quirky) >= 8:
                break
    # Your catchphrase: the phrase you typed in the most different prompts.
    grams = collections.Counter()
    typed, heads = [], set()
    for p in plist:  # short prompts only, one per opening, so pasted templates and app-made prompts drop out
        h = p[1][:32].lower()
        if len(p[1]) <= 180 and h not in heads:
            heads.add(h); typed.append(p)
    for p in typed:
        t = re.sub(r"\S*[/\\._@#=<>{}()\[\]`:]\S*", " ", p[1].lower())  # no urls, paths or code
        t = re.sub(r"\s+", " ", re.sub(r"[^a-z' ]", " ", t)).split()
        seen = set()
        for k in (4, 3, 2):
            for i in range(len(t) - k + 1):
                g = tuple(t[i:i + k])
                if sum(1 for w in g if w not in FILLER) < (2 if k > 2 else 2) or g in seen:
                    continue
                seen.add(g)
        for g in seen:
            grams[g] += 1
    phrases = []
    for g, n in sorted(grams.items(), key=lambda kv: -(kv[1] * (1 + .35 * (len(kv[0]) - 2)))):
        if n < 6:
            break
        txt = " ".join(g)
        if any(txt in q["phrase"] or q["phrase"] in txt for q in phrases):
            continue
        phrases.append({"phrase": txt, "count": n})
        if len(phrases) >= 5:
            break

    def pdict(p):
        return {"text": p[1], "date": dt.date.fromtimestamp(p[0]).isoformat(), "project": p[3]} if p else None

    data = {
        "year": a.year,
        "prev_year": prev_year,
        "generated_at": dt.datetime.now().isoformat(timespec="seconds"),
        "totals": {
            "sessions": len(live_sessions),
            "prompts": len(plist),
            "claude_replies": len(usage),
            "hours_together": round(wall / 3600, 1),
            "claude_hours": round(claude_time / 3600, 1),
            "active_days": len(days),
            "projects": len(proj_time),
            "tokens_total": sum(tok),
            "tokens_in": tok[0], "tokens_out": tok[1], "tokens_cache_write": tok[2], "tokens_cache_read": tok[3],
            "tool_calls": sum(tool_counts.values()),
            "lines_added": lines_added, "lines_removed": lines_removed, "files_touched": files_touched,
            "subagents": subagents,
            "longest_streak_days": best, "streak_end": streak_end.isoformat() if streak_end else None,
            "avg_prompt_chars": round(sum(p[2] for p in plist) / len(plist)),
            "peak_parallel_sessions": len(peak_set),
            "peak_parallel_at": dt.datetime.fromtimestamp(peak_bucket * 600).isoformat(timespec="minutes"),
        },
        "projects": [{"name": n, "hours": round(h, 1), "sessions": proj_sessions[n]} for n, h in proj_time.most_common(8)],
        "hours": [round(h, 2) for h in hours],
        "peak_hour": max(range(24), key=lambda h: hours[h]),
        "peak_hour_label": hour_label(max(range(24), key=lambda h: hours[h])),
        "weekdays": [round(h, 2) for h in weekdays],
        "months": [round(h, 2) for h in months],
        "daily": {d: round(daily[d], 2) for d in days},
        "busiest_day": {"date": busiest_day, "hours": round(busiest_hours, 1), "prompts": len(busiest_prompts),
                         "sample": busiest_prompts[0][1] if busiest_prompts else None},
        "longest_focus": {"hours": round((focus[1] - focus[0] + TAIL) / 3600, 1),
                           "start": dt.datetime.fromtimestamp(focus[0]).isoformat(timespec="minutes"),
                           "end": dt.datetime.fromtimestamp(focus[1]).isoformat(timespec="minutes"),
                           "prompts": len(focus_prompts),
                           "first_prompt": focus_prompts[0][1] if focus_prompts else None,
                           "project": focus_prompts[0][3] if focus_prompts else None},
        "tools": [{"name": n, "count": c} for n, c in tool_counts.most_common(10)],
        "models": [{"name": n, "count": c} for n, c in models.most_common(6)],
        "first_prompt": pdict(plist[0]),
        "latest_prompt": pdict(plist[-1]),
        "top_words": [{"word": w, "count": c} for w, c in words.most_common(12)],
        "quirky_words": quirky,
        "catchphrases": phrases,
        "archetype": {"key": arch, "title": ARCHETYPES[arch][0], "line": ARCHETYPES[arch][1],
                       "scores": {k: round(v, 3) for k, v in sorted(scores.items(), key=lambda kv: -kv[1])}},
        "night_share": round(night, 3),
        "cost": _cost_block(model_cost, unpriced, months, a, tok),
    }
    with open(a.out, "w") as f:
        json.dump(data, f, indent=1)
    t = data["totals"]
    print(f"Wrote {a.out}: {t['sessions']} sessions, {t['hours_together']}h together, {t['tokens_total']:,} tokens", file=sys.stderr)


if __name__ == "__main__":
    main()
