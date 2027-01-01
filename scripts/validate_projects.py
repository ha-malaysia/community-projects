#!/usr/bin/env python3
"""Validate projects.json schema, categories, URLs, and uniqueness."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

PROJECTS_FILE = Path(__file__).resolve().parent.parent / "projects.json"
VALID_CATEGORIES = {"energy", "climate", "transport", "islamic", "diy"}
REQUIRED_STR_FIELDS = (
    "slug",
    "name",
    "category",
    "tag",
    "author",
    "description",
    "link",
    "linkLabel",
    "added_at",
)
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
SHARED_GROUP_URLS = {
    "https://www.facebook.com/groups/homeassistantmalaysia",
    "https://www.facebook.com/groups/homeassistantmalaysia/",
    "https://www.facebook.com/groups/homeassistantmalaysia/learning_content/",
}


def main() -> int:
    if not PROJECTS_FILE.exists():
        print(f"ERROR: {PROJECTS_FILE} not found", file=sys.stderr)
        return 1

    try:
        data = json.loads(PROJECTS_FILE.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"ERROR: Invalid JSON in projects.json: {exc}", file=sys.stderr)
        return 1

    if not isinstance(data, dict) or not isinstance(data.get("projects"), list):
        print("ERROR: projects.json must be an object with a 'projects' array", file=sys.stderr)
        return 1

    projects = data["projects"]
    errors: list[str] = []

    if data.get("count") != len(projects):
        errors.append(f"Top-level 'count' ({data.get('count')}) does not match len(projects) ({len(projects)})")

    seen_slugs: set[str] = set()
    seen_links: set[str] = set()

    for idx, item in enumerate(projects):
        prefix = f"projects[{idx}]"
        if not isinstance(item, dict):
            errors.append(f"{prefix}: must be a JSON object")
            continue

        for field in REQUIRED_STR_FIELDS:
            val = item.get(field)
            if not isinstance(val, str) or not val.strip():
                errors.append(f"{prefix}: missing or empty required string '{field}'")

        slug = item.get("slug", "")
        if isinstance(slug, str) and slug:
            if not SLUG_RE.match(slug):
                errors.append(f"{prefix}: invalid slug '{slug}' (lowercase letters, digits, hyphens only)")
            if slug in seen_slugs:
                errors.append(f"{prefix}: duplicate slug '{slug}'")
            seen_slugs.add(slug)

        cat = item.get("category")
        if cat not in VALID_CATEGORIES:
            errors.append(f"{prefix}: invalid category '{cat}' (must be one of {sorted(VALID_CATEGORIES)})")

        link = item.get("link", "")
        if isinstance(link, str) and link:
            if not link.startswith("https://"):
                errors.append(f"{prefix}: link '{link}' must start with https://")
            norm_link = link.rstrip("/").lower()
            if link not in SHARED_GROUP_URLS and norm_link in seen_links:
                errors.append(f"{prefix}: duplicate link '{link}'")
            seen_links.add(norm_link)

        added_at = item.get("added_at", "")
        if isinstance(added_at, str) and added_at and not DATE_RE.match(added_at):
            errors.append(f"{prefix}: added_at '{added_at}' must be YYYY-MM-DD")

        repo = item.get("repo")
        if repo is not None and (not isinstance(repo, str) or not REPO_RE.match(repo)):
            errors.append(f"{prefix}: invalid repo '{repo}' (expected owner/name or null)")

        stars = item.get("stars")
        if stars is not None and (not isinstance(stars, int) or isinstance(stars, bool) or stars < 0):
            errors.append(f"{prefix}: stars must be a non-negative integer or null")

        last_pushed = item.get("last_pushed")
        if last_pushed is not None and (not isinstance(last_pushed, str) or not DATE_RE.match(last_pushed)):
            errors.append(f"{prefix}: last_pushed '{last_pushed}' must be YYYY-MM-DD or null")

        desc = item.get("description", "")
        if isinstance(desc, str) and len(desc) > 280:
            errors.append(f"{prefix}: description exceeds 280 characters ({len(desc)})")

    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1

    print(f"OK: validated {len(projects)} projects in projects.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
