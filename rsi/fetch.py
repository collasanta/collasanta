"""Pull @collasanta's contribution calendar from the GitHub GraphQL API and compute
every number the cards show. Nothing is hardcoded: run it again and the cards change.

Token: env GH_TOKEN / GITHUB_TOKEN (in the Action), else `gh auth token` (locally).
For private-repo commits to count, the token must belong to the user (a PAT).
"""
import datetime as dt, json, math, os, subprocess, urllib.request

LOGIN = os.environ.get("RSI_LOGIN", "collasanta")


def token():
    t = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    return t or subprocess.check_output(["gh", "auth", "token"], text=True).strip()


def gql(q, tok):
    req = urllib.request.Request("https://api.github.com/graphql", json.dumps({"query": q}).encode(),
                                 {"Authorization": f"bearer {tok}", "Content-Type": "application/json"})
    out = json.load(urllib.request.urlopen(req))
    if "errors" in out:
        raise SystemExit(out["errors"])
    return out["data"]


def fetch():
    tok = token()
    created = gql(f'query{{user(login:"{LOGIN}"){{createdAt}}}}', tok)["user"]["createdAt"][:10]
    today = dt.date.today()
    days = {}
    for y in range(int(created[:4]), today.year + 1):
        q = (f'query{{user(login:"{LOGIN}"){{contributionsCollection(from:"{y}-01-01T00:00:00Z",to:"{y}-12-31T23:59:59Z")'
             '{contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}')
        for w in gql(q, tok)["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]:
            for d in w["contributionDays"]:
                if created <= d["date"] <= str(today):
                    days[d["date"]] = d["contributionCount"]
    return created, today, days


def stats(created, today, days):
    ks = sorted(days)
    monthly = {}
    for k in ks:
        monthly[k[:7]] = monthly.get(k[:7], 0) + days[k]
    yearly = {}
    for k in ks:
        yearly[int(k[:4])] = yearly.get(int(k[:4]), 0) + days[k]
    # full years only for the yearly table (skip the signup stub year if < 30 days)
    first_full = int(created[:4]) + (1 if created[5:] > "12-01" else 0)
    yearly = {y: c for y, c in yearly.items() if y >= first_full}

    def win(a, b):
        return sum(days.get(str(a + dt.timedelta(i)), 0) for i in range((b - a).days + 1))

    last365 = win(today - dt.timedelta(364), today)
    prev365 = win(today - dt.timedelta(729), today - dt.timedelta(365))
    last30 = win(today - dt.timedelta(29), today)
    prev30 = win(today - dt.timedelta(59), today - dt.timedelta(30))

    # exponential fit on full years, current year annualised
    ys = sorted(yearly)
    vals = [yearly[y] * (365 / today.timetuple().tm_yday if y == today.year else 1) for y in ys]
    lx = [math.log(max(v, 1)) for v in vals]
    mx, my = sum(ys) / len(ys), sum(lx) / len(lx)
    b = sum((y - mx) * (l - my) for y, l in zip(ys, lx)) / sum((y - mx) ** 2 for y in ys)
    a = my - b * mx
    ss_res = sum((l - (a + b * y)) ** 2 for y, l in zip(ys, lx))
    ss_tot = sum((l - my) ** 2 for l in lx) or 1
    factors = [vals[i] / vals[i - 1] for i in range(1, len(vals))]

    # RSI(14), Wilder, on monthly totals (current month annualised to a full month)
    mk = sorted(monthly)
    mv = [monthly[k] for k in mk]
    dim = (dt.date(today.year + (today.month == 12), today.month % 12 + 1, 1) - dt.timedelta(1)).day
    mv_rsi = mv[:-1] + [mv[-1] * dim / today.day]
    d = [mv_rsi[i] - mv_rsi[i - 1] for i in range(1, len(mv_rsi))]
    rsi_series = [None] * len(mv)
    if len(d) >= 14:
        ag = sum(max(x, 0) for x in d[:14]) / 14
        al = sum(max(-x, 0) for x in d[:14]) / 14
        rsi_series[14] = 100 - 100 / (1 + ag / al) if al else 100
        for i in range(14, len(d)):
            ag = (ag * 13 + max(d[i], 0)) / 14
            al = (al * 13 + max(-d[i], 0)) / 14
            rsi_series[i + 1] = 100 - 100 / (1 + ag / al) if al else 100

    cum, s = [], 0
    for x in mv:
        s += x
        cum.append(s)

    monday = today - dt.timedelta(today.weekday())
    this_week = win(monday, today)
    last_week_same = win(monday - dt.timedelta(7), today - dt.timedelta(7))
    last_week = win(monday - dt.timedelta(7), monday - dt.timedelta(1))
    this_month = win(today.replace(day=1), today)
    pm_end = today.replace(day=1) - dt.timedelta(1)
    last_month_same = win(pm_end.replace(day=1), pm_end.replace(day=min(today.day, pm_end.day)))

    return dict(
        today_count=days.get(str(today), 0), this_week=this_week, last_week=last_week, last_week_same=last_week_same, week_start=str(monday),
        this_month=this_month, last_month_same=last_month_same,
        login=LOGIN, created=created, today=str(today), total=sum(days.values()),
        months=mk, monthly=mv, cumulative=cum, yearly=yearly, year_factors=factors,
        growth_per_year=math.exp(b), fit_a=a, fit_b=b, doubling_days=365 * math.log(2) / b, r2=1 - ss_res / ss_tot,
        last365=last365, yoy=last365 / max(prev365, 1), last30=last30, mom=last30 / max(prev30, 1),
        per_day=last30 / 30, rsi=rsi_series[-1], rsi_series=rsi_series,
        accelerating=all(factors[i] > factors[i - 1] for i in range(1, len(factors))),
    )


if __name__ == "__main__":
    s = stats(*fetch())
    json.dump(s, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "stats.json"), "w"), indent=1)
    print({k: s[k] for k in ("total", "yearly", "year_factors", "growth_per_year", "doubling_days", "r2", "yoy", "per_day", "rsi", "accelerating")})
