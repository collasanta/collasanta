"""commits.exe, step 1: pull a user's contribution calendar from the GitHub GraphQL API
and compute every number the card shows. Writes stats.json next to this file.

Who: env COMMITS_EXE_LOGIN, else the owner of the repo the Action runs in
(GITHUB_REPOSITORY_OWNER), else the account `gh` is logged in as.
Token: env GH_TOKEN / GITHUB_TOKEN (in the Action), else `gh auth token` (locally).
Private contributions count when the profile has "Include private contributions" on.
"""
import datetime as dt, json, math, os, subprocess, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
YEARS_SHOWN = 5


def token():
    t = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    return t or subprocess.check_output(["gh", "auth", "token"], text=True).strip()


def gql(q, tok):
    req = urllib.request.Request("https://api.github.com/graphql", json.dumps({"query": q}).encode(),
                                 {"Authorization": f"bearer {tok}", "Content-Type": "application/json",
                                  "User-Agent": "commits-exe"})
    out = json.load(urllib.request.urlopen(req))
    if "errors" in out:
        raise SystemExit(out["errors"])
    return out["data"]


def login(tok):
    l = os.environ.get("COMMITS_EXE_LOGIN") or os.environ.get("GITHUB_REPOSITORY_OWNER")
    return l or gql("query{viewer{login}}", tok)["viewer"]["login"]


def fetch():
    tok = token()
    who = login(tok)
    created = gql(f'query{{user(login:"{who}"){{createdAt}}}}', tok)["user"]["createdAt"][:10]
    today = dt.date.today()
    days = {}
    for y in range(int(created[:4]), today.year + 1):
        q = (f'query{{user(login:"{who}"){{contributionsCollection(from:"{y}-01-01T00:00:00Z",to:"{y}-12-31T23:59:59Z")'
             '{contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}')
        for w in gql(q, tok)["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]:
            for d in w["contributionDays"]:
                if created <= d["date"] <= str(today):
                    days[d["date"]] = d["contributionCount"]
    return who, created, today, days


def stats(who, created, today, days):
    ks = sorted(days)
    monthly = {}
    for k in ks:
        monthly[k[:7]] = monthly.get(k[:7], 0) + days[k]
    yearly = {}
    for k in ks:
        yearly[int(k[:4])] = yearly.get(int(k[:4]), 0) + days[k]
    # the signup year is only a stub unless the account was made in its first two months
    first = int(created[:4]) + (1 if created[5:] >= "03-01" and int(created[:4]) < today.year else 0)
    yearly = {y: c for y, c in yearly.items() if y >= first}
    yearly = dict(sorted(yearly.items())[-YEARS_SHOWN:])

    def win(a, b):
        return sum(days.get(str(a + dt.timedelta(i)), 0) for i in range((b - a).days + 1))

    # exponential fit on the years shown, current year annualised
    ys = sorted(yearly)
    vals = [yearly[y] * (365 / today.timetuple().tm_yday if y == today.year else 1) for y in ys]
    if len(ys) >= 2:
        lx = [math.log(max(v, 1)) for v in vals]
        mx, my = sum(ys) / len(ys), sum(lx) / len(lx)
        b = sum((y - mx) * (l - my) for y, l in zip(ys, lx)) / sum((y - mx) ** 2 for y in ys)
    else:
        b = 0.0
    factors = [vals[i] / max(vals[i - 1], 1) for i in range(1, len(vals))]

    monday = today - dt.timedelta(today.weekday())
    pm_end = today.replace(day=1) - dt.timedelta(1)
    return dict(
        login=who, created=created, today=str(today), total=sum(days.values()),
        months=sorted(monthly), monthly=[monthly[k] for k in sorted(monthly)],
        yearly=yearly, year_factors=factors, growth_per_year=math.exp(b),
        accelerating=len(factors) >= 2 and all(factors[i] > factors[i - 1] for i in range(1, len(factors))),
        this_week=win(monday, today), week_start=str(monday),
        last_week=win(monday - dt.timedelta(7), monday - dt.timedelta(1)),
        this_month=win(today.replace(day=1), today),
        last_month_same=win(pm_end.replace(day=1), pm_end.replace(day=min(today.day, pm_end.day))),
    )


if __name__ == "__main__":
    s = stats(*fetch())
    json.dump(s, open(os.path.join(HERE, "stats.json"), "w"), indent=1)
    print({k: s[k] for k in ("login", "total", "yearly", "growth_per_year", "accelerating")})
