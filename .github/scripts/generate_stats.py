import json
import os
import urllib.request
from datetime import datetime, timezone

OWNER = os.environ.get("GITHUB_USER", "rahulgirishkumar99")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT_PATH = os.environ.get("OUT_PATH", "dist/github-stats.svg")

QUERY = """
query($login: String!) {
  user(login: $login) {
    name
    login
    followers { totalCount }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
      totalCount
      nodes {
        stargazerCount
      }
    }
    pullRequests(first: 1) { totalCount }
    issues(first: 1) { totalCount }
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
      totalPullRequestContributions
      totalIssueContributions
      totalPullRequestReviewContributions
    }
  }
}
"""

def fetch_stats():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": OWNER}}).encode("utf-8"),
        headers={
            "Authorization": f"bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "github-stats-action",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "errors" in data:
        raise RuntimeError(f"GraphQL errors: {data['errors']}")
    user = data["data"]["user"]
    stars = sum(n["stargazerCount"] for n in user["repositories"]["nodes"])
    cc = user["contributionsCollection"]
    commits = cc["totalCommitContributions"] + cc["restrictedContributionsCount"]
    prs = max(user["pullRequests"]["totalCount"], cc["totalPullRequestContributions"])
    issues = max(user["issues"]["totalCount"], cc["totalIssueContributions"])
    repos = user["repositories"]["totalCount"]
    followers = user["followers"]["totalCount"]
    name = user["name"] or user["login"]
    return {
        "name": name,
        "stars": stars,
        "commits": commits,
        "prs": prs,
        "issues": issues,
        "repos": repos,
        "followers": followers,
    }

def escape_xml(s: str) -> str:
    return (
        str(s)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )

def render_svg(stats: dict) -> str:
    title = escape_xml(f"{stats['name']}'s GitHub Stats")
    year = datetime.now(timezone.utc).year
    rows = [
        ("Total Stars Earned:", stats["stars"], "#f8d847", "M8 .25a.75.75 0 01.673.418l1.882 3.815 4.21.612a.75.75 0 01.416 1.279l-3.046 2.97.719 4.192a.75.75 0 01-1.088.791L8 12.347l-3.766 1.98a.75.75 0 01-1.088-.79l.72-4.194L.818 6.374a.75.75 0 01.416-1.28l4.21-.611L7.327.668A.75.75 0 018 .25z"),
        (f"Total Commits ({year}):", stats["commits"], "#fe428e", "M1.643 3.143L.427 1.927A.25.25 0 000 2.104V5.75c0 .138.112.25.25.25h3.646a.25.25 0 00.177-.427L2.715 4.215a6.5 6.5 0 11-1.18 4.458.75.75 0 10-1.493.154 8.001 8.001 0 101.6-5.684zM7.75 4a.75.75 0 01.75.75v2.992l2.028.812a.75.75 0 01-.557 1.392l-2.5-1A.75.75 0 017 8.25v-3.5A.75.75 0 017.75 4z"),
        ("Total PRs:", stats["prs"], "#a9fef7", "M7.177 3.073L9.573.677A.25.25 0 0110 .854v4.792a.25.25 0 01-.427.177L7.177 3.427a.25.25 0 010-.354zM3.75 2.5a.75.75 0 100 1.5.75.75 0 000-1.5zm-2.25.75a2.25 2.25 0 113 2.122v5.256a2.251 2.251 0 11-1.5 0V5.372A2.25 2.25 0 011.5 3.25zM11 2.5h-1V4h1a1 1 0 011 1v5.628a2.251 2.251 0 101.5 0V5A2.5 2.5 0 0011 2.5zm1 10.25a.75.75 0 111.5 0 .75.75 0 01-1.5 0zM3.75 12a.75.75 0 100 1.5.75.75 0 000-1.5z"),
        ("Total Issues:", stats["issues"], "#f8d847", "M8 1.5a6.5 6.5 0 100 13 6.5 6.5 0 000-13zM0 8a8 8 0 1116 0A8 8 0 010 8zm9 3a1 1 0 11-2 0 1 1 0 012 0zm-.25-6.25a.75.75 0 00-1.5 0v3.5a.75.75 0 001.5 0v-3.5z"),
        ("Public Repositories:", stats["repos"], "#a9fef7", "M2 2.5A2.5 2.5 0 014.5 0h8.75a.75.75 0 01.75.75v12.5a.75.75 0 01-.75.75h-2.5a.75.75 0 110-1.5h1.75v-2h-8a1 1 0 00-.714 1.7.75.75 0 01-1.072 1.05A2.495 2.495 0 012 11.5v-9zm10.5-1V9h-8c-.356 0-.694.074-1 .208V2.5a1 1 0 011-1h8zM5 12.25v3.25a.25.25 0 00.4.2l1.45-1.087a.25.25 0 01.3 0L8.6 15.7a.25.25 0 00.4-.2v-3.25a.25.25 0 00-.25-.25h-3.5a.25.25 0 00-.25.25z"),
        ("Followers:", stats["followers"], "#fe428e", "M5.5 3.5a2 2 0 100 4 2 2 0 000-4zM2 5.5a3.5 3.5 0 115.898 2.549 5.507 5.507 0 013.034 4.084.75.75 0 11-1.482.235 4.001 4.001 0 00-7.9 0 .75.75 0 01-1.482-.236A5.507 5.507 0 013.102 8.05 3.49 3.49 0 012 5.5zM11 4a.75.75 0 100 1.5 1.5 1.5 0 01.666 2.844.75.75 0 00-.416.672v.352a.75.75 0 00.574.73c1.2.289 2.162 1.2 2.522 2.372a.75.75 0 101.434-.44 5.01 5.01 0 00-2.56-3.012A3 3 0 0011 4z"),
    ]

    items_svg = []
    y = 66
    for label, value, color, icon_path in rows:
        items_svg.append(
            f'<g transform="translate(25, {y})">'
            f'<svg width="16" height="16" viewBox="0 0 16 16" fill="{color}">'
            f'<path fill-rule="evenodd" d="{icon_path}"/></svg>'
            f'<text x="26" y="12.5" class="stat-label">{escape_xml(label)}</text>'
            f'<text x="265" y="12.5" class="stat-value" text-anchor="end">{escape_xml(value)}</text>'
            f'</g>'
        )
        y += 28

    total_score = stats["stars"] * 4 + stats["commits"] * 2 + stats["prs"] * 5 + stats["issues"] * 3 + stats["repos"] * 2 + stats["followers"] * 3
    if total_score >= 200:
        grade = "A+"
    elif total_score >= 100:
        grade = "A"
    elif total_score >= 50:
        grade = "B+"
    elif total_score >= 20:
        grade = "B"
    else:
        grade = "C+"

    ring_cx, ring_cy, ring_r = 390, 132, 42
    circumference = 2 * 3.14159265 * ring_r
    progress = min(0.95, max(0.18, total_score / 150.0))
    dash_offset = circumference * (1 - progress)

    return f'''<svg width="465" height="238" viewBox="0 0 465 238" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{title}">
  <style>
    .header {{ font: 700 18px 'Segoe UI', Ubuntu, Sans-Serif; fill: #fe428e; }}
    .stat-label {{ font: 600 14px 'Segoe UI', Ubuntu, "Helvetica Neue", Sans-Serif; fill: #a9fef7; }}
    .stat-value {{ font: 700 14px 'Segoe UI', Ubuntu, "Helvetica Neue", Sans-Serif; fill: #a9fef7; }}
    .rank-text {{ font: 800 24px 'Segoe UI', Ubuntu, Sans-Serif; fill: #f8d847; }}
    .rank-sub {{ font: 600 10px 'Segoe UI', Ubuntu, Sans-Serif; fill: #fe428e; letter-spacing: 0.08em; }}
  </style>
  <rect x="0.5" y="0.5" width="464" height="237" rx="8" fill="#141321" stroke="#fe428e" stroke-opacity="0.35"/>
  <text x="25" y="36" class="header">{title}</text>
  {''.join(items_svg)}
  <g>
    <circle cx="{ring_cx}" cy="{ring_cy}" r="{ring_r}" stroke="#fe428e" stroke-opacity="0.2" stroke-width="6" fill="none"/>
    <circle cx="{ring_cx}" cy="{ring_cy}" r="{ring_r}" stroke="#fe428e" stroke-width="6" fill="none"
            stroke-linecap="round" stroke-dasharray="{circumference:.1f}" stroke-dashoffset="{dash_offset:.1f}"
            transform="rotate(-90 {ring_cx} {ring_cy})"/>
    <text x="{ring_cx}" y="{ring_cy + 8}" class="rank-text" text-anchor="middle">{grade}</text>
    <text x="{ring_cx}" y="{ring_cy + 62}" class="rank-sub" text-anchor="middle">RANK</text>
  </g>
</svg>
'''

def main():
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    stats = fetch_stats()
    svg = render_svg(stats)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Generated {OUT_PATH} for {OWNER}: {stats}")

if __name__ == "__main__":
    main()
