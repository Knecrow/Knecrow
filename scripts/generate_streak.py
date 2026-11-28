import json
import os
import sys
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

QUERY = """query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}"""

def get_contributions(username, token):
    body = json.dumps({"query": QUERY, "variables": {"login": username}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={"Authorization": f"bearer {token}", "User-Agent": "streak-card"},
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.load(resp)
    if data.get("errors") or not data.get("data", {}).get("user"):
        raise RuntimeError(f"GitHub API error: {data.get('errors')}")

    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = [
        (datetime.strptime(d["date"], "%Y-%m-%d").date(), d["contributionCount"])
        for w in cal["weeks"] for d in w["contributionDays"]
    ]
    days.sort(key=lambda x: x[0])
    return days, cal["totalContributions"]

def calculate_streaks(days):
    if not days:
        return 0, 0
        
    day_map = {d: c for d, c in days}
    today = datetime.now().date()
    yesterday = today - timedelta(days=1)
    
    # Calculate current streak
    curr_streak = 0
    check_day = today
    if day_map.get(today, 0) == 0:
        check_day = yesterday
        
    while day_map.get(check_day, 0) > 0:
        curr_streak += 1
        check_day -= timedelta(days=1)
        
    # Calculate longest streak
    longest_streak = 0
    temp_streak = 0
    for d, c in days:
        if c > 0:
            temp_streak += 1
            if temp_streak > longest_streak:
                longest_streak = temp_streak
        else:
            temp_streak = 0
            
    return curr_streak, longest_streak

def generate_svg(total, curr, longest, output_path):
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="495" height="195" viewBox="0 0 495 195" fill="none">
  <rect width="495" height="195" rx="10" fill="#120E24" stroke="#00E5FF" stroke-width="1"/>
  
  <!-- Total Contributions Section -->
  <g transform="translate(85, 95)" text-anchor="middle">
    <text y="-25" fill="#00E5FF" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif" font-size="28" font-weight="700">{total}</text>
    <text y="5" fill="#E0E6ED" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif" font-size="14" font-weight="600">Total Contributions</text>
    <text y="25" fill="#7E8B9B" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif" font-size="11">Yearly Overview</text>
  </g>

  <line x1="170" y1="35" x2="170" y2="160" stroke="#251F3D" stroke-width="1"/>

  <!-- Current Streak Section -->
  <g transform="translate(247, 95)" text-anchor="middle">
    <circle cx="0" cy="-30" r="26" fill="#1B1536" stroke="#00E5FF" stroke-width="2"/>
    <path d="M-6 -22 C-6 -34 6 -32 6 -40 C10 -34 8 -22 -6 -22 Z" fill="#FF2A85" stroke="#120E24" stroke-width="3" paint-order="stroke" transform="translate(0, -36)"/>
    <text y="-30" dominant-baseline="central" fill="#00E5FF" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif" font-size="{28 if curr < 100 else 20}" font-weight="700">{curr}</text>
    <text y="15" fill="#00E5FF" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif" font-size="14" font-weight="700">Current Streak</text>
    <text y="35" fill="#00E5FF" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif" font-size="11">Active Streak Days</text>
  </g>

  <line x1="325" y1="35" x2="325" y2="160" stroke="#251F3D" stroke-width="1"/>

  <!-- Longest Streak Section -->
  <g transform="translate(410, 95)" text-anchor="middle">
    <text y="-25" fill="#00E5FF" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif" font-size="28" font-weight="700">{longest}</text>
    <text y="5" fill="#E0E6ED" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif" font-size="14" font-weight="600">Longest Streak</text>
    <text y="25" fill="#7E8B9B" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif" font-size="11">Personal Best (Days)</text>
  </g>
</svg>"""
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Generated {output_path}")

if __name__ == "__main__":
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("GITHUB_TOKEN is not set")
    # Fail loudly instead of overwriting a good card with zeros.
    days, total = get_contributions("Knecrow", token)
    curr, longest = calculate_streaks(days)
    out = Path(__file__).resolve().parent.parent / "assets" / "streak.svg"
    generate_svg(total, curr, longest, out)
