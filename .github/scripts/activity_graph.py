"""Render the last 31 days of GitHub contributions in both README themes."""

import json
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""


def contributions(login):
    response = subprocess.check_output(
        ["gh", "api", "graphql", "-f", f"query={QUERY}", "-f", f"login={login}"],
        timeout=60,
    )
    calendar = json.loads(response)["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = [day for week in calendar["weeks"] for day in week["contributionDays"]][-31:]
    data = [(date.fromisoformat(d["date"]), d["contributionCount"]) for d in days]
    if len(data) != 31 or any(
        day != data[0][0] + timedelta(days=i) or type(count) is not int or count < 0
        for i, (day, count) in enumerate(data)
    ):
        raise ValueError("Expected 31 consecutive days of contribution counts")
    return data


def render(data, background, text, line):
    peak = max(count for _, count in data)
    step = 1
    while 5 * step < peak:
        step *= 2
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="420" viewBox="0 0 1200 420">',
        f'<title>Contribution Graph, {data[0][0]} to {data[-1][0]}</title>',
        f'<rect width="1200" height="420" fill="{background}"/>',
        f'<g font-family="Segoe UI, Ubuntu, sans-serif" font-size="15" fill="{text}" text-anchor="middle">',
        '<text x="600" y="35" font-size="20" font-weight="600">Contribution Graph</text>',
        '<text transform="translate(24 205) rotate(-90)">Contributions</text>',
        '<text x="625" y="407">Days</text>',
    ]
    for i in range(6):
        y = 340 - i * 54
        svg.append(f'<path d="M85 {y}h1080" stroke="{text}" opacity=".18" stroke-dasharray="3 5"/>')
        svg.append(f'<text x="72" y="{y+5}" text-anchor="end">{i*step}</text>')

    points, markers = [], []
    for i, (day, count) in enumerate(data):
        x = 85 + i * 36
        y = 340 - count * 54 / step
        points.append(f"{x},{y:.2f}")
        markers.append(f'<circle cx="{x}" cy="{y:.2f}" r="4" fill="#f78166">'
                       f'<title>{day}: {count}</title></circle>')
        svg.append(f'<text x="{x}" y="370">{day.day}</text>')
    path = " ".join(points)
    svg.extend([
        f'<polygon points="85,340 {path} 1165,340" fill="{line}" opacity=".13"/>',
        f'<polyline points="{path}" stroke="{line}" stroke-width="3" stroke-linejoin="round" fill="none"/>',
        *markers,
        '</g></svg>',
    ])
    return "\n".join(svg) + "\n"


if __name__ == "__main__":
    data = contributions(sys.argv[1])
    output = Path(sys.argv[2])
    (output / "activity-light.svg").write_text(render(data, "#ffffff", "#24292f", "#0969da"))
    (output / "activity-dark.svg").write_text(render(data, "#0d1117", "#e6edf3", "#58a6ff"))
