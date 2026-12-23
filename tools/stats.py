#!/usr/bin/env python3
"""Refresh data/stats.json from the GitHub GraphQL API. Standard library only.

Env: GITHUB_TOKEN, PROFILE_LOGIN. If the request fails, the script exits with an
error and leaves the last good numbers in place.
"""
import json
import os
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "data" / "stats.json"
API = os.environ.get("GITHUB_GRAPHQL_URL", "https://api.github.com/graphql")
QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""


def longest_streak(counts):
    best = run = 0
    for n in counts:
        run = run + 1 if n else 0
        best = max(best, run)
    return best


def summarise(calendar):
    days = sorted((d for w in calendar["weeks"] for d in w["contributionDays"]), key=lambda d: d["date"])
    counts = [d["contributionCount"] for d in days]
    return {
        # Rolling window: a calendar-year count would drop to zero every January.
        "title": "GitHub, last 12 months",
        "contributions": calendar["totalContributions"],
        "active_days": sum(1 for n in counts if n),
        "longest_streak": longest_streak(counts),
    }


def fetch(login, token):
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    req = urllib.request.Request(API, data=body, headers={
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "User-Agent": "profile-readme",
    })
    with urllib.request.urlopen(req, timeout=30) as res:
        payload = json.load(res)
    if payload.get("errors") or not (payload.get("data") or {}).get("user"):
        raise SystemExit(f"GitHub API returned no user data: {payload.get('errors')}")
    return payload["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def main():
    stats = summarise(fetch(os.environ["PROFILE_LOGIN"], os.environ["GITHUB_TOKEN"]))
    OUT.write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    print(stats)


if __name__ == "__main__":
    main()
