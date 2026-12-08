#!/usr/bin/env python3
"""Refresh the profile README with verified GitHub contribution metrics."""
from datetime import date, datetime, timedelta, timezone
import json
import os
import urllib.request

USERNAME = "muhil-amuthan"
README_PATH = "README.md"
START = "<!-- PROFILE-ACTIVITY:START -->"
END = "<!-- PROFILE-ACTIVITY:END -->"

query = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays { date contributionCount }
        }
      }
    }
    repositories(ownerAffiliations: OWNER, privacy: PUBLIC, first: 100) {
      totalCount
      nodes { stargazerCount }
    }
  }
}
"""

def github_graphql():
    token = os.environ["GH_TOKEN"]
    payload = json.dumps({"query": query, "variables": {"login": USERNAME}}).encode()
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "profile-readme-refresh",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.loads(response.read().decode())
    if result.get("errors"):
        raise RuntimeError(f"GitHub GraphQL returned errors: {result['errors']}")
    return result["data"]["user"]

def calculate_streak(days):
    ordered = sorted(days, key=lambda item: item["date"], reverse=True)
    today = date.today().isoformat()
    if ordered and ordered[0]["date"] == today and ordered[0]["contributionCount"] == 0:
        ordered = ordered[1:]
    streak = 0
    for item in ordered:
        if item["contributionCount"] <= 0:
            break
        streak += 1
    return streak

def main():
    user = github_graphql()
    calendar = user["contributionsCollection"]["contributionCalendar"]
    days = [day for week in calendar["weeks"] for day in week["contributionDays"]]
    repos = user["repositories"]
    stars = sum(repo["stargazerCount"] for repo in repos["nodes"])
    current_year = date.today().year
    year_contributions = sum(
        day["contributionCount"] for day in days
        if date.fromisoformat(day["date"]).year == current_year
    )
    streak = calculate_streak(days)
    updated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    section = f"""### Contribution snapshot

| Metric | Live value |
|---|---:|
| Contributions in {current_year} | **{year_contributions:,}** |
| Current contribution streak | **{streak} days** |
| Public repositories | **{repos['totalCount']}** |
| Stars across listed public repositories | **{stars}** |

<sub>Last refreshed: {updated_at} · Source: GitHub GraphQL API</sub>"""

    with open(README_PATH, "r", encoding="utf-8") as file:
        readme = file.read()
    if START not in readme or END not in readme:
        raise RuntimeError("README activity markers are missing.")
    before, remainder = readme.split(START, 1)
    _, after = remainder.split(END, 1)
    new_readme = before + START + "\n" + section + "\n" + END + after
    if new_readme != readme:
        with open(README_PATH, "w", encoding="utf-8") as file:
            file.write(new_readme)

if __name__ == "__main__":
    main()
