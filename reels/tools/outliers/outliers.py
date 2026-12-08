#!/usr/bin/env python3
"""Daily Instagram outlier report.

Reads the public reels of every account in brand/watchlist.txt through the official
Instagram Graph API (Business Discovery), scores each recent reel against its own
account's normal, and writes a ranked report.

    outlier multiple = reel views / median views of that account's recent reels

Default bar: >= 5x, >= 25,000 views, posted in the last 14 days.

Usage:
    python3 reels/tools/outliers/outliers.py            # run today's report
    python3 reels/tools/outliers/outliers.py --dry-run  # use saved snapshot, no API calls

The access token is never read from a file or printed. The cloud proxy adds it to every
request to graph.facebook.com. IG_TOKEN can hold a real token when running elsewhere.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import statistics
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

REELS_DIR = Path(__file__).resolve().parents[2]
WATCHLIST = REELS_DIR / "brand" / "watchlist.txt"
CONFIG = REELS_DIR / "config.json"
DATA = REELS_DIR / "data"
DAILY = REELS_DIR / "daily"

DEFAULTS = {
    "graph_api_version": "",      # "" = the app's default version
    "ig_user_id": "",             # your professional account's IG user id
    "min_multiple": 5.0,
    "min_views": 25_000,
    "max_age_days": 14,
    "baseline_reels": 30,         # how many recent reels set an account's normal
    "min_baseline_reels": 10,     # fewer than this = "low data"
    "early_hours": 24,            # reels younger than this are marked early
    "top_n": 15,
}

MEDIA_FIELDS = ("id,caption,media_type,media_product_type,permalink,timestamp,"
                "like_count,comments_count")


# ---------- data ----------

@dataclass
class Reel:
    id: str
    account: str
    permalink: str
    timestamp: str
    caption: str = ""
    views: int | None = None
    likes: int = 0
    comments: int = 0

    @property
    def posted(self) -> datetime:
        return parse_ts(self.timestamp)


@dataclass
class Account:
    username: str
    followers: int | None = None
    reels: list[Reel] = field(default_factory=list)
    metric: str = "views"         # "views", or "engagement" if views are unavailable
    error: str | None = None


@dataclass
class Outlier:
    reel: Reel
    metric: str
    value: int
    normal: float
    multiple: float
    age_hours: float
    comments_per_1k: float | None
    early: bool
    low_data: bool
    new: bool = True
    gained_since_last: int | None = None


# ---------- helpers ----------

def parse_ts(ts: str) -> datetime:
    # Graph API format: 2026-12-01T14:03:22+0000
    ts = re.sub(r"([+-]\d{2})(\d{2})$", r"\1:\2", ts.replace("Z", "+00:00"))
    return datetime.fromisoformat(ts)


def load_config() -> dict:
    cfg = dict(DEFAULTS)
    if CONFIG.exists():
        cfg.update(json.loads(CONFIG.read_text()))
    if os.environ.get("IG_USER_ID"):
        cfg["ig_user_id"] = os.environ["IG_USER_ID"]
    return cfg


def read_watchlist(path: Path = WATCHLIST) -> list[str]:
    """Instagram usernames from the watchlist. Accepts @handle, handle or a profile URL."""
    names = []
    for line in path.read_text().splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        token = line.split()[0]
        if "youtube.com" in token or "youtu.be" in token:
            continue  # YouTube channels are handled by a separate reader
        m = re.search(r"instagram\.com/([A-Za-z0-9._]+)", token)
        name = m.group(1) if m else token.lstrip("@")
        name = name.strip("/").lower()
        if name and name not in names:
            names.append(name)
    return names


def first_line(caption: str, limit: int = 90) -> str:
    line = next((l.strip() for l in (caption or "").splitlines() if l.strip()), "")
    line = line.replace("|", "/")
    return line if len(line) <= limit else line[: limit - 1] + "…"


# ---------- Graph API ----------

class GraphError(Exception):
    def __init__(self, status: int, payload: dict):
        self.status, self.payload = status, payload
        err = payload.get("error", {}) if isinstance(payload, dict) else {}
        self.code = err.get("code")
        super().__init__(f"HTTP {status}: {err.get('message', payload)}")


def graph_get(path: str, params: dict, cfg: dict) -> dict:
    base = "https://graph.facebook.com"
    if cfg.get("graph_api_version"):
        base += "/" + cfg["graph_api_version"]
    url = f"{base}/{path}?{urllib.parse.urlencode(params)}"
    # The proxy replaces this header's value with the saved token.
    token = os.environ.get("IG_TOKEN", "injected-by-proxy")
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            payload = json.load(e)
        except Exception:
            payload = {"error": {"message": e.reason}}
        raise GraphError(e.code, payload) from None


def discover(username: str, cfg: dict, with_views: bool = True) -> dict:
    media_fields = MEDIA_FIELDS + (",view_count" if with_views else "")
    fields = (f"business_discovery.username({username})"
              f"{{username,followers_count,media_count,"
              f"media.limit(50){{{media_fields}}}}}")
    return graph_get(cfg["ig_user_id"], {"fields": fields}, cfg)


def fetch_account(username: str, cfg: dict) -> Account:
    acct = Account(username)
    try:
        try:
            data = discover(username, cfg, with_views=True)
        except GraphError as e:
            if e.code != 100:          # 100 = invalid parameter/field
                raise
            data = discover(username, cfg, with_views=False)
            acct.metric = "engagement"
    except GraphError as e:
        acct.error = str(e)
        return acct
    bd = data.get("business_discovery", {})
    acct.followers = bd.get("followers_count")
    for m in bd.get("media", {}).get("data", []):
        if m.get("media_product_type") != "REELS":
            continue
        acct.reels.append(Reel(
            id=m["id"], account=username, permalink=m.get("permalink", ""),
            timestamp=m["timestamp"], caption=m.get("caption", ""),
            views=m.get("view_count"), likes=m.get("like_count", 0) or 0,
            comments=m.get("comments_count", 0) or 0))
    if acct.metric == "views" and acct.reels and all(r.views is None for r in acct.reels):
        acct.metric = "engagement"
    return acct


# ---------- scoring ----------

def value_of(reel: Reel, metric: str) -> int | None:
    if metric == "views":
        return reel.views
    return reel.likes + reel.comments


def score_account(acct: Account, cfg: dict, now: datetime) -> list[Outlier]:
    """Every recent reel of one account with its multiple (unfiltered)."""
    reels = sorted(acct.reels, key=lambda r: r.posted, reverse=True)
    baseline = [v for r in reels[: cfg["baseline_reels"]]
                if (v := value_of(r, acct.metric)) is not None]
    if not baseline:
        return []
    normal = statistics.median(baseline)
    low_data = len(baseline) < cfg["min_baseline_reels"]
    out = []
    for r in reels:
        v = value_of(r, acct.metric)
        if v is None:
            continue
        age_h = (now - r.posted).total_seconds() / 3600
        if age_h > cfg["max_age_days"] * 24:
            continue
        multiple = v / normal if normal > 0 else float("inf")
        cpk = (r.comments / r.views * 1000) if r.views else None
        out.append(Outlier(r, acct.metric, v, normal, multiple, age_h, cpk,
                           early=age_h < cfg["early_hours"], low_data=low_data))
    return out


def passes_bar(o: Outlier, cfg: dict) -> bool:
    if o.multiple < cfg["min_multiple"]:
        return False
    if o.metric == "views" and o.value < cfg["min_views"]:
        return False
    return True


def rank(outliers: list[Outlier]) -> list[Outlier]:
    # New first, then by multiple; low-data accounts sink below solid ones.
    return sorted(outliers, key=lambda o: (not o.new, o.low_data, -o.multiple))


# ---------- state ----------

def load_json(path: Path, default):
    return json.loads(path.read_text()) if path.exists() else default


def latest_snapshot(before: str) -> dict:
    snaps = sorted(p for p in (DATA / "snapshots").glob("*.json") if p.stem < before)
    return json.loads(snaps[-1].read_text()) if snaps else {}


def apply_history(outliers: list[Outlier], seen: dict, prev_snapshot: dict) -> None:
    prev = {r["id"]: r for a in prev_snapshot.get("accounts", []) for r in a.get("reels", [])}
    for o in outliers:
        o.new = o.reel.id not in seen
        if o.reel.id in prev:
            before = value_of(Reel(**prev[o.reel.id]), o.metric)
            if before is not None:
                o.gained_since_last = o.value - before


# ---------- report ----------

def fmt_n(n: float | None) -> str:
    if n is None:
        return "–"
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n / 1_000:.1f}K"
    return f"{n:.0f}"


def fmt_age(h: float) -> str:
    return f"{h:.0f} h" if h < 48 else f"{h / 24:.0f} d"


def render(day: str, hits: list[Outlier], accounts: list[Account], cfg: dict) -> str:
    lines = [f"# Outlier report: {day}", "",
             f"Bar: ≥{cfg['min_multiple']:g}× the account's normal, "
             f"≥{cfg['min_views']:,} views, last {cfg['max_age_days']} days. "
             f"Accounts read: {sum(1 for a in accounts if not a.error)}/{len(accounts)}.", ""]
    if not hits:
        lines += ["No reels cleared the bar today.", ""]
    else:
        lines += ["| # | Account | Reel | Views | Normal | × | Comments/1K | Age | Since last | First line |",
                  "|---|---------|------|-------|--------|---|-------------|-----|------------|------------|"]
        for i, o in enumerate(hits[: cfg["top_n"]], 1):
            tags = []
            if o.new:
                tags.append("NEW")
            if o.early:
                tags.append("early")
            if o.low_data:
                tags.append("low data")
            if o.metric == "engagement":
                tags.append("likes+comments")
            gained = ("+" + fmt_n(o.gained_since_last)) if o.gained_since_last else "–"
            lines.append(
                f"| {i} | @{o.reel.account} | [open]({o.reel.permalink}) {' '.join(tags)} | "
                f"{fmt_n(o.value)} | {fmt_n(o.normal)} | {o.multiple:.1f}× | "
                f"{'–' if o.comments_per_1k is None else f'{o.comments_per_1k:.1f}'} | "
                f"{fmt_age(o.age_hours)} | {gained} | {first_line(o.reel.caption)} |")
        lines.append("")
    lines += ["## Accounts", "",
              "| Account | Followers | Reels read | Normal | Status |",
              "|---------|-----------|------------|--------|--------|"]
    for a in accounts:
        vals = [v for r in a.reels[: cfg["baseline_reels"]] if (v := value_of(r, a.metric)) is not None]
        normal = statistics.median(vals) if vals else None
        if a.error:
            status = f"error: {a.error}"
        elif len(vals) < cfg["min_baseline_reels"]:
            status = "low data"
        else:
            status = "ok" if a.metric == "views" else "ok (likes+comments, no views)"
        lines.append(f"| @{a.username} | {fmt_n(a.followers)} | {len(a.reels)} | {fmt_n(normal)} | {status} |")
    return "\n".join(lines) + "\n"


# ---------- main ----------

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dry-run", action="store_true", help="re-score today's saved snapshot, no API calls")
    ap.add_argument("--date", help="report date YYYY-MM-DD (default: today, UTC)")
    args = ap.parse_args(argv)

    cfg = load_config()
    now = datetime.now(timezone.utc)
    day = args.date or now.strftime("%Y-%m-%d")
    snap_path = DATA / "snapshots" / f"{day}.json"

    if args.dry_run:
        snap = load_json(snap_path, None)
        if snap is None:
            print(f"No snapshot for {day}.", file=sys.stderr)
            return 1
        accounts = [Account(a["username"], a.get("followers"),
                            [Reel(**r) for r in a.get("reels", [])],
                            a.get("metric", "views"), a.get("error"))
                    for a in snap["accounts"]]
    else:
        if not cfg["ig_user_id"]:
            print("Set ig_user_id in reels/config.json (or IG_USER_ID) first.", file=sys.stderr)
            return 2
        accounts = []
        for name in read_watchlist():
            print(f"reading @{name} …", file=sys.stderr)
            accounts.append(fetch_account(name, cfg))
        snap_path.parent.mkdir(parents=True, exist_ok=True)
        snap_path.write_text(json.dumps(
            {"taken_at": now.isoformat(), "accounts": [asdict(a) for a in accounts]}, indent=1))

    scored = [o for a in accounts if not a.error for o in score_account(a, cfg, now)]
    hits = [o for o in scored if passes_bar(o, cfg)]
    seen_path = DATA / "seen.json"
    seen = load_json(seen_path, {})
    apply_history(hits, seen, latest_snapshot(day))
    hits = rank(hits)

    out = DAILY / day / "outliers.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(day, hits, accounts, cfg))

    if not args.dry_run:
        for o in hits:
            seen.setdefault(o.reel.id, {"first_seen": day, "permalink": o.reel.permalink})
        seen_path.write_text(json.dumps(seen, indent=1))

    print(out)
    errors = [a for a in accounts if a.error]
    for a in errors:
        print(f"@{a.username}: {a.error}", file=sys.stderr)
    return 0 if len(errors) < len(accounts) else 3


if __name__ == "__main__":
    sys.exit(main())
