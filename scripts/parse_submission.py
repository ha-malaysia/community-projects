#!/usr/bin/env python3
"""Parse a GitHub Issue Form submission and append the new project to projects.json."""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

PROJECTS_FILE = Path(__file__).resolve().parent.parent / "projects.json"

CATEGORY_MAP = {
    "energy & utilities": "energy",
    "weather, flood & ac": "climate",
    "transport & auto": "transport",
    "islamic & lifestyle": "islamic",
    "diy & hardware": "diy",
}

SHARED_GROUP_URLS = {
    "https://www.facebook.com/groups/homeassistantmalaysia",
    "https://www.facebook.com/groups/homeassistantmalaysia/",
    "https://www.facebook.com/groups/homeassistantmalaysia/learning_content/",
}


def write_output(key: str, value: str) -> None:
    out_path = os.environ.get("GITHUB_OUTPUT")
    if not out_path:
        print(f"OUTPUT {key}={value}")
        return
    clean = value.replace("\r", " ").replace("\n", " ").strip()
    with open(out_path, "a", encoding="utf-8") as fh:
        fh.write(f"{key}={clean}\n")


def parse_issue_sections(body: str) -> dict[str, str]:
    sections: dict[str, str] = {}
    current_heading: str | None = None
    buf: list[str] = []

    for line in body.splitlines():
        m = re.match(r"^###\s+(.+?)\s*$", line)
        if m:
            if current_heading is not None:
                sections[current_heading] = "\n".join(buf).strip()
            current_heading = m.group(1).strip().lower()
            buf = []
        else:
            buf.append(line)

    if current_heading is not None:
        sections[current_heading] = "\n".join(buf).strip()

    cleaned: dict[str, str] = {}
    for k, v in sections.items():
        if v.strip().lower() == "_no response_":
            cleaned[k] = ""
        else:
            cleaned[k] = v.strip()
    return cleaned


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return re.sub(r"-+", "-", s)[:64] or "community-project"


def parse_github_repo(url: str) -> str | None:
    m = re.match(r"^https://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?(?:/.*|\?.*|#.*)?$", url.strip())
    if not m:
        return None
    owner, repo = m.group(1), m.group(2)
    if owner.lower() in {"topics", "search", "orgs", "marketplace", "explore"}:
        return None
    return f"{owner}/{repo}"


def fetch_github_metadata(repo: str) -> tuple[int | None, str | None]:
    url = f"https://api.github.com/repos/{repo}"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "ha-malaysia-community-projects",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        stars = payload.get("stargazers_count")
        pushed = payload.get("pushed_at")
        return (
            int(stars) if isinstance(stars, int) else None,
            pushed[:10] if isinstance(pushed, str) and len(pushed) >= 10 else None,
        )
    except (urllib.error.URLError, TimeoutError, ValueError, json.JSONDecodeError) as exc:
        print(f"WARN: could not fetch GitHub metadata for {repo}: {exc}", file=sys.stderr)
        return None, None


def infer_link_label(url: str, repo: str | None) -> str:
    if repo:
        return "GitHub →"
    if "facebook.com/groups/homeassistantmalaysia/learning_content" in url.lower():
        return "Learning Guide →"
    if "facebook.com" in url.lower():
        return "View in Group →"
    return "View Project →"


def fail(reason: str) -> int:
    print(f"VALIDATION_ERROR: {reason}", file=sys.stderr)
    write_output("status", "invalid")
    write_output("error", reason)
    return 0


def main() -> int:
    body = os.environ.get("ISSUE_BODY", "")
    issue_author = os.environ.get("ISSUE_AUTHOR", "").strip()
    if not body.strip():
        return fail("Issue body is empty. Please use the **Submit a Malaysian Project / Integration** form.")

    sections = parse_issue_sections(body)
    name = sections.get("project / integration name", "").strip()
    link = sections.get("github repository or guide url", "").strip()
    category_raw = sections.get("directory category", "").strip()
    tag = sections.get("short tag (1–2 words)", "") or sections.get("short tag (1-2 words)", "")
    tag = tag.strip()
    author = sections.get("author / maintainer name", "").strip() or issue_author
    description = re.sub(
        r"\s+",
        " ",
        sections.get("short description (max 140 characters)", "")
        or sections.get("short description (1–2 sentences)", "")
        or sections.get("short description (1-2 sentences)", ""),
    ).strip()

    missing = [
        label
        for label, val in [
            ("Project / Integration Name", name),
            ("GitHub Repository or Guide URL", link),
            ("Directory Category", category_raw),
            ("Short Tag", tag),
            ("Author / Maintainer Name", author),
            ("Short Description", description),
        ]
        if not val
    ]
    if missing:
        return fail(f"Missing required fields: {', '.join(missing)}.")

    if not link.startswith("https://") or " " in link:
        return fail("Project URL must be a valid `https://` URL with no spaces.")

    category = CATEGORY_MAP.get(category_raw.lower())
    if not category:
        return fail(f"Unrecognized category `{category_raw}`. Please select one of the dropdown categories.")

    if len(description) > 140:
        return fail(f"Short description is {len(description)} characters (maximum is 140). Please keep it concise.")

    data = json.loads(PROJECTS_FILE.read_text(encoding="utf-8"))
    projects = data.get("projects", [])

    norm_link = link.rstrip("/").lower()
    if link not in SHARED_GROUP_URLS:
        for existing in projects:
            if existing.get("link", "").rstrip("/").lower() == norm_link:
                return fail(f"This project URL is already listed under **{existing.get('name')}** (`{existing.get('slug')}`).")

    repo = parse_github_repo(link)
    base_slug = slugify(repo.split("/")[1] if repo else name)
    existing_slugs = {p.get("slug") for p in projects}
    slug = base_slug
    counter = 2
    while slug in existing_slugs:
        slug = f"{base_slug}-{counter}"
        counter += 1

    stars: int | None = None
    last_pushed: str | None = None
    if repo:
        stars, last_pushed = fetch_github_metadata(repo)

    now = datetime.now(timezone.utc)
    new_entry = {
        "slug": slug,
        "name": name,
        "category": category,
        "tag": tag,
        "author": author,
        "description": description,
        "link": link,
        "linkLabel": infer_link_label(link, repo),
        "repo": repo,
        "stars": stars,
        "last_pushed": last_pushed,
        "added_at": now.strftime("%Y-%m-%d"),
    }

    projects.append(new_entry)
    data["updated_at"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    data["count"] = len(projects)
    data["projects"] = projects

    PROJECTS_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    write_output("status", "ok")
    write_output("slug", slug)
    write_output("name", name)
    write_output("category", category)
    write_output("repo", repo or "")
    print(f"Added project '{name}' (slug={slug}, category={category}, stars={stars})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
