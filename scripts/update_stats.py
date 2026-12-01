"""Refresh telemetry numbers inside assets/bento-telemetry.svg from the GitHub API."""

import json
import os
import re
import urllib.request

USERNAME = os.environ.get("GITHUB_USERNAME", "dhyeykhanpara21")
TOKEN = os.environ.get("GITHUB_TOKEN", "")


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


def main():
    user = gh_get(f"https://api.github.com/users/{USERNAME}")
    repos = fetch_all_repos(USERNAME)

    public_repos = user.get("public_repos", len(repos))
    followers = user.get("followers", 0)
    stars = sum(r.get("stargazers_count", 0) for r in repos)
    forks = sum(r.get("forks_count", 0) for r in repos)

    svg_path = os.path.join("assets", "bento-telemetry.svg")
    with open(svg_path, "r", encoding="utf-8") as f:
        svg = f.read()

    replacements = {
        "stat-repos": str(public_repos),
        "stat-followers": str(followers),
        "stat-stars": str(stars),
        "stat-forks": str(forks),
    }
    for elem_id, value in replacements.items():
        svg = re.sub(
            rf'(<text\s+id="{elem_id}"[^>]*>)([^<]*)(</text>)',
            rf"\g<1>{value}\g<3>",
            svg,
        )

    with open(svg_path, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Updated {svg_path}: {replacements}")


if __name__ == "__main__":
    main()
