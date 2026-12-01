"""Refresh live GitHub stats in SVG cards directly from the GitHub API."""

from collections import Counter
import json
import os
import re
import urllib.request

USERNAME = os.environ.get("GITHUB_USERNAME", "dhyeykhanpara21")
TOKEN = os.environ.get("GITHUB_TOKEN", "")

FEATURED_REPOS = {
    "assets/project-1.svg": "dhyeykhanpara21/pal-ai-assistant",
    "assets/project-2.svg": "dhyeykhanpara21/3.demo.shubh.sangam1",
    "assets/project-3.svg": "dhyeykhanpara21/Nixkart",
    "assets/project-4.svg": "original-client-sites/reshape-fitness-new-final",
}


def gh_get(url: str):
    headers = {"User-Agent": "profile-stats-updater"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_all_repos(username: str):
    repos = []
    page = 1
    while True:
        batch = gh_get(f"https://api.github.com/users/{username}/repos?per_page=100&page={page}")
        if not batch:
            break
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return repos


def replace_text_by_id(svg: str, elem_id: str, value: str) -> str:
    return re.sub(
        rf'(<text\s+id="{elem_id}"[^>]*>)([^<]*)(</text>)',
        rf"\g<1>{value}\g<3>",
        svg,
    )


def replace_rect_geom(svg: str, elem_id: str, x: int, width: int) -> str:
    def _sub(match):
        tag = match.group(0)
        tag = re.sub(r'x="\d+"', f'x="{x}"', tag)
        tag = re.sub(r'width="\d+"', f'width="{width}"', tag)
        return tag

    return re.sub(rf'<rect\s+id="{elem_id}"[^>]*/>', _sub, svg)


def update_telemetry(user, repos):
    svg_path = os.path.join("assets", "bento-telemetry.svg")
    with open(svg_path, "r", encoding="utf-8") as f:
        svg = f.read()

    values = {
        "stat-repos": str(user.get("public_repos", len(repos))),
        "stat-followers": str(user.get("followers", 0)),
        "stat-stars": str(sum(r.get("stargazers_count", 0) for r in repos)),
        "stat-forks": str(sum(r.get("forks_count", 0) for r in repos)),
    }
    for elem_id, val in values.items():
        svg = replace_text_by_id(svg, elem_id, val)

    with open(svg_path, "w", encoding="utf-8") as f:
        f.write(svg)
    return values


def update_languages(repos):
    counts = Counter(r["language"] for r in repos if r.get("language"))
    total = sum(counts.values()) or 1
    ranked = counts.most_common()

    top4 = ranked[:4]
    rest = ranked[4:]
    slots = [(name, cnt) for name, cnt in top4]
    if rest:
        rest_label = " · ".join(name for name, _ in rest[:3])
        slots.append((rest_label, sum(cnt for _, cnt in rest)))

    svg_path = os.path.join("assets", "bento-langs.svg")
    with open(svg_path, "r", encoding="utf-8") as f:
        svg = f.read()

    svg = replace_text_by_id(svg, "lang-total", f"{total} REPOS")

    # 520px total track minus 2px gaps between segments
    gap = 2
    usable_width = 520 - gap * max(0, len(slots) - 1)
    cursor_x = 30

    for idx, (name, cnt) in enumerate(slots, start=1):
        pct = round((cnt / total) * 100, 1)
        seg_w = max(8, round(usable_width * (cnt / total)))
        if idx == len(slots):
            seg_w = max(8, (30 + 520) - cursor_x)

        svg = replace_text_by_id(svg, f"lang-{idx}-name", name)
        svg = replace_text_by_id(svg, f"lang-{idx}-pct", f"{pct}%")
        svg = replace_rect_geom(svg, f"bar-{idx}", cursor_x, seg_w)
        cursor_x += seg_w + gap

    with open(svg_path, "w", encoding="utf-8") as f:
        f.write(svg)
    return {name: f"{round((cnt / total) * 100, 1)}%" for name, cnt in slots}


def update_projects():
    results = {}
    for svg_path, full_name in FEATURED_REPOS.items():
        data = gh_get(f"https://api.github.com/repos/{full_name}")
        stars = data.get("stargazers_count", 0)
        forks = data.get("forks_count", 0)

        with open(svg_path, "r", encoding="utf-8") as f:
            svg = f.read()
        svg = replace_text_by_id(svg, "repo-stars", f"★ {stars}")
        svg = replace_text_by_id(svg, "repo-forks", f"⑂ {forks}")
        with open(svg_path, "w", encoding="utf-8") as f:
            f.write(svg)
        results[full_name] = {"stars": stars, "forks": forks}
    return results


def main():
    user = gh_get(f"https://api.github.com/users/{USERNAME}")
    repos = fetch_all_repos(USERNAME)
    telemetry = update_telemetry(user, repos)
    langs = update_languages(repos)
    projects = update_projects()
    print("Telemetry:", telemetry)
    print("Languages:", langs)
    print("Projects:", projects)


if __name__ == "__main__":
    main()
