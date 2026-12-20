#!/usr/bin/env python3
"""Generate a radical-themed SVG card showing Most Starred and Recent GitHub repos."""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "KuroSeinenbutV2")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUTPUT_PATH = Path(os.environ.get("OUTPUT_PATH", "assets/repos.svg"))
MAX_STARRED = 2
MAX_RECENT = 2
MAX_NAME_LEN = 22

# Matches github-readme-stats `radical` theme
BG_COLOR = "#141321"
BORDER_COLOR = "#e4e2e2"
TITLE_COLOR = "#fe428e"
TEXT_COLOR = "#a9fef7"
MUTED_COLOR = "#8f98a8"
ICON_COLOR = "#f8d847"

STAR_ICON = (
    '<path fill-rule="evenodd" d="M8 .25a.75.75 0 01.673.418l1.882 3.815 '
    '4.21.612a.75.75 0 01.416 1.279l-3.046 2.97.719 4.192a.75.75 0 '
    '01-1.088.791L8 12.347l-3.766 1.98a.75.75 0 01-1.088-.79l.72-4.194L.818 '
    '6.374a.75.75 0 01.416-1.28l4.21-.611L7.327.668A.75.75 0 018 .25z"/>'
)

FORK_ICON = (
    '<path fill-rule="evenodd" d="M5 3.25a.75.75 0 11-1.5 0 .75.75 0 '
    '011.5 0zm0 2.122a2.25 2.25 0 10-1.5 0v.878A2.25 2.25 0 005.75 '
    '8.5h1.5v2.128a2.251 2.251 0 101.5 0V8.5h1.5a2.25 2.25 0 '
    '002.25-2.25v-.878a2.25 2.25 0 10-1.5 0v.878a.75.75 0 '
    '01-.75.75h-4.5A.75.75 0 015 6.25v-.878zm3.75 7.378a.75.75 0 11-1.5 0 '
    '.75.75 0 011.5 0zm3-8.75a.75.75 0 100-1.5.75.75 0 000 1.5z"/>'
)

REPO_ICON = (
    '<path fill-rule="evenodd" d="M2 2.5A2.5 2.5 0 014.5 0h8.75a.75.75 0 '
    '01.75.75v12.5a.75.75 0 01-.75.75h-2.5a.75.75 0 110-1.5h1.75v-2h-8a1 1 0 '
    '00-.714 1.7.75.75 0 01-1.072 1.05A2.495 2.495 0 012 11.5v-9zm10.5-1V9h-8'
    'c-.356 0-.694.074-1 .208V2.5a1 1 0 011-1h8zM5 12.25v3.25a.25.25 0 '
    '00.4.2l1.45-1.087a.25.25 0 01.3 0L8.6 15.7a.25.25 0 00.4-.2v-3.25a.25.25 '
    '0 00-.25-.25h-3.5a.25.25 0 00-.25.25z"/>'
)


def fetch_repos(username: str) -> list[dict]:
    repos: list[dict] = []
    page = 1
    while True:
        url = (
            f"https://api.github.com/users/{username}/repos"
            f"?per_page=100&page={page}&type=owner&sort=pushed"
        )
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": f"{username}-profile-repos-card",
        }
        if TOKEN:
            headers["Authorization"] = f"Bearer {TOKEN}"
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=20) as resp:
            batch = json.loads(resp.read().decode("utf-8"))
        if not batch:
            break
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return repos


def truncate(text: str, max_len: int = MAX_NAME_LEN) -> str:
    if len(text) <= max_len:
        return text
    return text[: max_len - 1].rstrip("-_") + "…"


def format_month_year(iso_ts: str | None) -> str:
    if not iso_ts:
        return ""
    try:
        parsed = dt.datetime.fromisoformat(iso_ts.replace("Z", "+00:00"))
        return parsed.strftime("%b %Y")
    except ValueError:
        return iso_ts[:7]


def format_count(count: int) -> str:
    if count >= 1000:
        return f"{count / 1000:.1f}".rstrip("0").rstrip(".") + "k"
    return str(count)


def render_starred_row(
    y: int,
    name: str,
    stars: str,
    forks: str,
    star_w: float,
    fork_w: float,
    delay_ms: int,
) -> str:
    safe_name = html.escape(truncate(name))
    safe_stars = html.escape(stars)
    safe_forks = html.escape(forks)

    fork_text_x = 260.0
    fork_icon_x = fork_text_x - fork_w - 13.5
    star_text_x = fork_icon_x - 10.0
    star_icon_x = star_text_x - star_w - 13.5

    return f"""  <g class="stagger" style="animation-delay: {delay_ms}ms" transform="translate(20, {y})">
    <svg class="icon" x="0" y="-11" width="13" height="13" viewBox="0 0 16 16">{REPO_ICON}</svg>
    <text class="repo" x="19" y="0">{safe_name}</text>
    <svg class="icon" x="{star_icon_x:.1f}" y="-9.5" width="11" height="11" viewBox="0 0 16 16">{STAR_ICON}</svg>
    <text class="meta" x="{star_text_x:.1f}" y="0" text-anchor="end" fill="{TEXT_COLOR}">{safe_stars}</text>
    <svg class="meta-icon" x="{fork_icon_x:.1f}" y="-9.5" width="11" height="11" viewBox="0 0 16 16">{FORK_ICON}</svg>
    <text class="meta" x="{fork_text_x:.1f}" y="0" text-anchor="end" fill="{MUTED_COLOR}">{safe_forks}</text>
  </g>"""


def render_recent_row(
    y: int,
    name: str,
    meta: str,
    delay_ms: int,
) -> str:
    safe_name = html.escape(truncate(name))
    safe_meta = html.escape(meta)
    return f"""  <g class="stagger" style="animation-delay: {delay_ms}ms" transform="translate(20, {y})">
    <svg class="icon" x="0" y="-11" width="13" height="13" viewBox="0 0 16 16">{REPO_ICON}</svg>
    <text class="repo" x="19" y="0">{safe_name}</text>
    <text class="meta" x="260" y="0" text-anchor="end" fill="{MUTED_COLOR}">{safe_meta}</text>
  </g>"""


def build_svg(starred: list[dict], recent: list[dict]) -> str:
    rows: list[str] = []
    delay = 150

    top_starred = starred[:MAX_STARRED]
    if top_starred:
        star_labels = [format_count(int(r.get("stargazers_count", 0))) for r in top_starred]
        fork_labels = [format_count(int(r.get("forks_count", 0))) for r in top_starred]
        # Reserve aligned column width across displayed rows
        star_w = max(len(s) for s in star_labels) * 6.8
        fork_w = max(len(f) for f in fork_labels) * 6.8
        for i, repo in enumerate(top_starred):
            rows.append(
                render_starred_row(
                    49 + i * 21,
                    repo["name"],
                    star_labels[i],
                    fork_labels[i],
                    star_w,
                    fork_w,
                    delay,
                )
            )
            delay += 120
    else:
        rows.append(
            '  <text class="meta" x="20" y="49" fill="' + MUTED_COLOR + '">No repositories yet</text>'
        )

    if recent:
        for i, repo in enumerate(recent[:MAX_RECENT]):
            meta = format_month_year(repo.get("pushed_at") or repo.get("created_at"))
            rows.append(render_recent_row(121 + i * 21, repo["name"], meta, delay))
            delay += 120
    else:
        rows.append(
            '  <text class="meta" x="20" y="121" fill="' + MUTED_COLOR + '">No repositories yet</text>'
        )

    rows_svg = "\n".join(rows)
    desc_starred = ", ".join(
        f'{r["name"]} ({r.get("stargazers_count", 0)} stars, {r.get("forks_count", 0)} forks)'
        for r in top_starred
    )
    desc_recent = ", ".join(
        f'{r["name"]} ({format_month_year(r.get("pushed_at"))})' for r in recent[:MAX_RECENT]
    )
    desc = html.escape(f"Most Starred: {desc_starred}. Recent Repos: {desc_recent}.")

    return f"""<svg
  width="300"
  height="165"
  viewBox="0 0 300 165"
  fill="none"
  xmlns="http://www.w3.org/2000/svg"
  role="img"
  aria-labelledby="titleId descId"
>
  <title id="titleId">{html.escape(USERNAME)}'s Most Starred and Recent Repos</title>
  <desc id="descId">{desc}</desc>
  <style>
    .header {{
      font: 600 14px 'Segoe UI', Ubuntu, Sans-Serif;
      fill: {TITLE_COLOR};
      animation: fadeInAnimation 0.8s ease-in-out forwards;
    }}
    .repo {{
      font: 600 12.2px 'Segoe UI', Ubuntu, "Helvetica Neue", Sans-Serif;
      fill: {TEXT_COLOR};
    }}
    .meta {{
      font: 500 11px 'Segoe UI', Ubuntu, "Helvetica Neue", Sans-Serif;
    }}
    .icon {{
      fill: {ICON_COLOR};
    }}
    .meta-icon {{
      fill: {MUTED_COLOR};
    }}
    .stagger {{
      opacity: 0;
      animation: fadeInAnimation 0.3s ease-in-out forwards;
    }}
    @keyframes fadeInAnimation {{
      from {{ opacity: 0; }}
      to {{ opacity: 1; }}
    }}
    @media (prefers-reduced-motion: reduce) {{
      .header, .stagger {{
        opacity: 1;
        animation: none;
      }}
    }}
  </style>

  <rect
    data-testid="card-bg"
    x="0.5"
    y="0.5"
    rx="4.5"
    width="299"
    height="164"
    fill="{BG_COLOR}"
    stroke="{BORDER_COLOR}"
    stroke-opacity="1"
  />

  <text class="header" x="20" y="29">Most Starred</text>
  <line x1="20" y1="84" x2="280" y2="84" stroke="{BORDER_COLOR}" stroke-opacity="0.18" stroke-width="1"/>
  <text class="header" x="20" y="102">Recent Repos</text>

{rows_svg}
</svg>
"""


def main() -> int:
    try:
        raw_repos = fetch_repos(USERNAME)
    except urllib.error.URLError as exc:
        print(f"Failed to fetch repositories for {USERNAME}: {exc}", file=sys.stderr)
        return 1

    # Exclude forks and the profile README repository itself
    own_repos = [
        r
        for r in raw_repos
        if not r.get("fork")
        and not r.get("private")
        and r.get("name", "").lower() != USERNAME.lower()
    ]

    starred = sorted(
        own_repos,
        key=lambda r: (
            int(r.get("stargazers_count", 0)),
            int(r.get("forks_count", 0)),
            r.get("pushed_at") or "",
        ),
        reverse=True,
    )

    recent = sorted(
        own_repos,
        key=lambda r: r.get("pushed_at") or r.get("created_at") or "",
        reverse=True,
    )

    svg = build_svg(starred, recent)
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(svg, encoding="utf-8")
    print(f"Wrote {OUTPUT_PATH} ({len(own_repos)} eligible repos)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
