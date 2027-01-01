#!/usr/bin/env python3
"""Refresh GitHub star counts and last_pushed dates in projects.json."""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

PROJECTS_FILE = Path(__file__).resolve().parent.parent / "projects.json"


def fetch_repo(repo: str, token: str | None) -> tuple[int | None, str | None]:
    url = f"https://api.github.com/repos/{repo}"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "ha-malaysia-community-projects",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    stars = payload.get("stargazers_count")
    pushed = payload.get("pushed_at")
    return (
        int(stars) if isinstance(stars, int) else None,
        pushed[:10] if isinstance(pushed, str) and len(pushed) >= 10 else None,
    )


def main() -> int:
    data = json.loads(PROJECTS_FILE.read_text(encoding="utf-8"))
    projects = data.get("projects", [])
    token = os.environ.get("GITHUB_TOKEN")

    changed = False
    checked = 0
    failed = 0

    for item in projects:
        repo = item.get("repo")
        if not repo:
            continue
        checked += 1
        try:
            stars, pushed = fetch_repo(repo, token)
            if stars is not None and item.get("stars") != stars:
                item["stars"] = stars
                changed = True
            if pushed is not None and item.get("last_pushed") != pushed:
                item["last_pushed"] = pushed
                changed = True
        except (urllib.error.URLError, TimeoutError, ValueError, json.JSONDecodeError) as exc:
            failed += 1
            print(f"WARN: skipped {repo}: {exc}", file=sys.stderr)

    if changed:
        data["updated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        data["count"] = len(projects)
        PROJECTS_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Updated projects.json ({checked} repos checked, {failed} skipped)")
    else:
        print(f"No star/activity changes ({checked} repos checked, {failed} skipped)")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
