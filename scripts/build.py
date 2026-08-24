#!/usr/bin/env python3
"""Fetch curveen-khoo's repos via the authenticated GitHub API and bake
project cards into a deployable copy of index.html under _site/."""
import json
import os
import re
import shutil
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API_BASE = "https://api.github.com"


def gh_api(path, token):
    req = urllib.request.Request(
        f"{API_BASE}{path}",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "curveen-portfolio-build",
        },
    )
    with urllib.request.urlopen(req) as resp:
        return json.load(resp)


def fetch_repos(token, sort, order):
    repos = []
    page = 1
    while True:
        batch = gh_api(
            f"/user/repos?per_page=100&page={page}&sort={sort}"
            f"&direction={order}&visibility=all&affiliation=owner",
            token,
        )
        if not batch:
            break
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return repos


def escape(text):
    if not text:
        return ""
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def build_card(repo):
    name = escape(repo["name"])
    desc = escape(repo.get("description") or "")
    url = repo["html_url"]
    language = escape(repo.get("language") or "")
    stars = repo.get("stargazers_count", 0)
    bottom_bits = []
    if language:
        bottom_bits.append(f'<span><i class="fas fa-code"></i> &nbsp;{language}</span>')
    bottom_bits.append(f'<span><i class="fas fa-star"></i> &nbsp;{stars}</span>')
    if repo.get("private"):
        bottom_bits.append('<span><i class="fas fa-lock"></i> &nbsp;Private</span>')
    return f'''          <a href="{url}" target="_blank">
            <section>
              <div class="section_title">{name}</div>
              <div class="about_section">{desc}</div>
              <div class="bottom_section">
                {''.join(bottom_bits)}
              </div>
            </section>
          </a>'''


def main():
    token = os.environ.get("GH_PORTFOLIO_TOKEN")
    if not token:
        sys.exit("GH_PORTFOLIO_TOKEN env var is required")

    with open(os.path.join(ROOT, "config.json")) as f:
        config = json.load(f)[0]

    sort = config.get("sort", "created")
    order = config.get("order", "desc")
    include_fork = config.get("includeFork", False)
    exclude = set(config.get("excludeRepos", []))

    repos = fetch_repos(token, sort, order)
    repos = [
        r for r in repos
        if (include_fork or not r.get("fork")) and r["name"] not in exclude
    ]

    work_cards = "\n".join(build_card(r) for r in repos)

    with open(os.path.join(ROOT, "index.html")) as f:
        html = f.read()

    html = re.sub(
        r"<!-- WORK_CARDS_START -->.*?<!-- WORK_CARDS_END -->",
        f"<!-- WORK_CARDS_START -->\n{work_cards}\n<!-- WORK_CARDS_END -->",
        html,
        flags=re.DOTALL,
    )

    out_dir = os.path.join(ROOT, "_site")
    if os.path.exists(out_dir):
        shutil.rmtree(out_dir)
    os.makedirs(out_dir)

    with open(os.path.join(out_dir, "index.html"), "w") as f:
        f.write(html)

    for fname in ("index.css", "config.json"):
        src = os.path.join(ROOT, fname)
        if os.path.exists(src):
            shutil.copy(src, os.path.join(out_dir, fname))

    print(f"Built {len(repos)} project cards into _site/index.html")


if __name__ == "__main__":
    main()
