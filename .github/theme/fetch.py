"""Download the public activity that scenes.py draws, into data.json (standard library only).

    GITHUB_TOKEN=... python .github/theme/fetch.py

If GitHub can't be reached, data.json is left alone and yesterday's copy is drawn again.
"""

import json
import os
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
USER = json.loads((HERE / "profile.json").read_text(encoding="utf-8"))["username"]
QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection { contributionCalendar { weeks { contributionDays { date contributionCount } } } }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC,
                 orderBy: {field: PUSHED_AT, direction: DESC}) {
      nodes { name pushedAt primaryLanguage { name } }
    }
  }
}"""


def main():
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("GITHUB_TOKEN is not set")
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json", "User-Agent": "daily-theme"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.load(response)
    if result.get("errors"):
        sys.exit(f"GraphQL error: {result['errors']}")
    user = result["data"]["user"]
    weeks = user["contributionsCollection"]["contributionCalendar"]["weeks"]
    data = {
        "weeks": [[[d["date"], d["contributionCount"]] for d in w["contributionDays"]] for w in weeks],
        "repos": [
            {"name": r["name"], "pushed": r["pushedAt"][:10], "lang": (r["primaryLanguage"] or {}).get("name")}
            for r in user["repositories"]["nodes"]
            if r["pushedAt"]
        ],
    }
    if not data["weeks"]:
        sys.exit("Empty calendar — keeping the old data.json")
    (HERE / "data.json").write_text(
        json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"{len(data['weeks'])} weeks, {len(data['repos'])} repos")


if __name__ == "__main__":
    main()
