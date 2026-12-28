"""Generate local GitHub profile cards from public, non-fork repositories."""
import argparse
from collections import Counter
from html import escape
import json
import os
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
USERNAME = "charan-90395"
PALETTE = ["#55dcc2", "#60a5fa", "#a78bfa", "#f5bd79", "#f472b6"]
BG, STROKE, TEXT, MUTED = "#101c2f", "#304b60", "#f0f7fb", "#b9ccdb"


def read_repos():
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-stats",
               "X-GitHub-Api-Version": "2022-11-28"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    repos, page = [], 1
    while True:
        url = f"https://api.github.com/users/{quote(USERNAME)}/repos?type=owner&per_page=100&page={page}"
        with urlopen(Request(url, headers=headers), timeout=30) as response:
            batch = json.load(response)
        if not isinstance(batch, list):
            raise ValueError("Unexpected GitHub repository response")
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return repos


def frame(title, content):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="420" height="178" viewBox="0 0 420 178" role="img">
  <title>{escape(title)}</title>
  <rect x="1" y="1" width="418" height="176" rx="13" fill="{BG}" stroke="{STROKE}"/>
  <g font-family="system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif">
    <text x="20" y="32" font-size="17" font-weight="650" fill="#55dcc2">{escape(title)}</text>
    {content}
  </g>
</svg>
'''


def generate(repos, destination):
    repos = [r for r in repos if not r.get("private") and not r.get("fork")]
    metrics = [("Repositories", len(repos)),
               ("Stars received", sum(r.get("stargazers_count", r.get("stars", 0)) for r in repos)),
               ("Forks received", sum(r.get("forks_count", r.get("forks", 0)) for r in repos))]
    nodes = []
    for i, (label, value) in enumerate(metrics):
        y = 64 + i * 42
        nodes.append(f'<text x="20" y="{y}" fill="{MUTED}" font-size="14">{label}</text>')
        nodes.append(f'<text x="395" y="{y+2}" text-anchor="end" fill="{TEXT}" font-size="24" font-weight="700">{value}</text>')
        if i < 2:
            nodes.append(f'<path d="M20 {y+15} H400" stroke="{STROKE}" opacity=".6"/>')
    stats = frame("GitHub stats · public repos", "\n    ".join(nodes))

    languages = Counter(r["language"] for r in repos if r.get("language"))
    ordered = sorted(languages.items(), key=lambda item: (-item[1], item[0].lower()))
    if len(ordered) > 4:
        ordered = ordered[:4] + [("Other", sum(n for _, n in ordered[4:]))]
    total = sum(n for _, n in ordered)
    nodes = ['<rect x="20" y="49" width="380" height="9" rx="4.5" fill="#304b60"/>']
    x = 20.0
    if total:
        for i, (label, n) in enumerate(ordered):
            w = 380 * n / total
            nodes.append(f'<rect x="{x:.2f}" y="49" width="{w:.2f}" height="9" fill="{PALETTE[i]}"/>')
            x += w
        for i, (label, n) in enumerate(ordered):
            y = 79 + i * 17
            nodes.append(f'<circle cx="25" cy="{y-4}" r="4" fill="{PALETTE[i]}"/>')
            nodes.append(f'<text x="36" y="{y}" font-size="12.5" fill="{TEXT}">{escape(label)}</text>')
            nodes.append(f'<text x="398" y="{y}" font-size="12.5" fill="{MUTED}" text-anchor="end">{100*n/total:.0f}%</text>')
    else:
        nodes.append(f'<text x="20" y="85" font-size="13" fill="{MUTED}">No detected languages</text>')
    nodes.append(f'<text x="20" y="167" font-size="10.5" fill="{MUTED}">Primary language by public repository count</text>')
    langs = frame("Top languages", "\n    ".join(nodes))
    destination.mkdir(parents=True, exist_ok=True)
    (destination / "github-stats.svg").write_text(stats, encoding="utf-8")
    (destination / "top-languages.svg").write_text(langs, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--fixture", type=Path, help="Use a local public repository metadata snapshot for testing")
    parser.add_argument("--out", type=Path, default=ROOT / "assets")
    args = parser.parse_args()
    repos = json.loads(args.fixture.read_text(encoding="utf-8")) if args.fixture else read_repos()
    generate(repos, args.out)
