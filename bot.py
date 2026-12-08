COURSE = "425"
NETID = "tmkelleh"

"""
Login Analysis audit bot.

Run from the repo root:  python bot.py
Each part of the lab adds one more function to this script.
FACTS.md and everything in charts/ are regenerated on every run.
"""

import numbers
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # write image files; no screen needed
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

REPO_DIR = Path(__file__).parent
DATA_DIR = REPO_DIR / "data"
LOG_PATH = DATA_DIR / "login_log.csv.gz"
EMPLOYEE_PATH = DATA_DIR / "employee_data.csv"
FACTS_PATH = REPO_DIR / "FACTS.md"
CHART_DIR = REPO_DIR / "charts"

DAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

# POLICY.md: assume "today" is December 1, 2022 for any staleness question.
AS_OF = pd.Timestamp("2022-12-01")


def load_data():
    """Read both data files. Blank cells stay as missing (NaN), never 0.

    Adds parsed date columns alongside the originals:
      log:       LoginDate  (from Date, YYYY-MM-DD)
      employees: Start, End (from StartDate/EndDate, M/D/YYYY; blank -> NaT)
                 EmployeeName (FirstName + " " + LastName)
    """
    log = pd.read_csv(LOG_PATH)  # pandas reads the .gz directly
    employees = pd.read_csv(EMPLOYEE_PATH)

    log["LoginDate"] = pd.to_datetime(log["Date"], format="%Y-%m-%d")
    employees["Start"] = pd.to_datetime(employees["StartDate"], format="%m/%d/%Y")
    employees["End"] = pd.to_datetime(employees["EndDate"], format="%m/%d/%Y")
    employees["EmployeeName"] = employees["FirstName"] + " " + employees["LastName"]
    return log, employees


def md_table(df):
    """Render a DataFrame as a GitHub markdown table (no extra dependencies)."""
    def fmt(v):
        if pd.isna(v):
            return ""
        if isinstance(v, pd.Timestamp):
            return v.strftime("%Y-%m-%d")
        if isinstance(v, (bool, np.bool_)):
            return str(bool(v))
        if isinstance(v, numbers.Integral):
            return f"{v:,}"
        return str(v)

    header = "| " + " | ".join(df.columns) + " |"
    sep = "|" + "|".join("---" for _ in df.columns) + "|"
    rows = ["| " + " | ".join(fmt(v) for v in row) + " |" for row in df.itertuples(index=False)]
    return "\n".join([header, sep] + rows)


def save_csv(df, name):
    """Write a result CSV to the repo root and return its file name."""
    path = REPO_DIR / name
    df.to_csv(path, index=False, date_format="%Y-%m-%d")
    return path.name


def part2_basic_questions(log, employees):
    """Part 2: totals, failure rate, day-of-week pattern, attempts per active day."""
    # a. Total login attempts
    total = len(log)

    # b. Percentage of attempts that failed
    failures = (log["LoginSuccess"] == "Failure").sum()
    pct_failed = round(failures / total * 100, 2)

    # c. Attempts by day of week (Monday -> Sunday), plus a bar chart
    weekday = log["LoginDate"].dt.day_name()
    by_day = weekday.value_counts().reindex(DAY_ORDER, fill_value=0)

    CHART_DIR.mkdir(exist_ok=True)
    chart_path = CHART_DIR / "logins_by_day_of_week.png"
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar(by_day.index, by_day.values, color="#4C72B0")
    ax.set_title("Login attempts by day of week (May 1 - Nov 30, 2022)")
    ax.set_ylabel("Login attempts")
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    for x, v in zip(by_day.index, by_day.values):
        ax.text(x, v, f"{v:,}", ha="center", va="bottom", fontsize=8)
    fig.tight_layout()
    fig.savefig(chart_path, dpi=150)
    plt.close(fig)

    # d. Average attempts per employee per day they were actually active.
    #    Employees only (usernames found in employee_data.csv); pooled:
    #    total employee attempts / number of (employee, date) pairs with >= 1 attempt.
    emp_log = log[log["UserName"].isin(employees["UserName"])]
    user_days = emp_log.groupby(["UserName", "Date"]).size()
    avg_per_active_day = round(user_days.sum() / len(user_days), 2)

    lines = [
        "## Part 2 — Basic questions",
        "",
        f"**a. Total login attempts:** {total:,}",
        "",
        f"**b. Percentage of attempts that failed:** {pct_failed:.2f}% "
        f"({failures:,} failures)",
        "",
        "**c. Login attempts by day of week:**",
        "",
        "| Day | Attempts |",
        "|---|---:|",
    ]
    lines += [f"| {day} | {count:,} |" for day, count in by_day.items()]
    lines += [
        "",
        f"![Login attempts by day of week]({chart_path.relative_to(REPO_DIR).as_posix()})",
        "",
        f"**d. Average login attempts per employee per active day:** {avg_per_active_day:.2f}",
        "",
        f"Computed as {user_days.sum():,} attempts by usernames in employee_data.csv "
        f"÷ {len(user_days):,} employee-days with at least one attempt. "
        "Usernames not in employee_data.csv are excluded.",
    ]
    return "\n".join(lines)


def login_counts_by_user(log):
    """Successful / failed / total attempts for every username in the log."""
    counts = (
        log.assign(
            Success=log["LoginSuccess"].eq("Success"),
            Failure=log["LoginSuccess"].eq("Failure"),
        )
        .groupby("UserName")[["Success", "Failure"]]
        .sum()
        .rename(columns={"Success": "SuccessfulLogins", "Failure": "FailedLogins"})
    )
    counts["TotalAttempts"] = counts["SuccessfulLogins"] + counts["FailedLogins"]
    return counts.reset_index()


def part3_employee_logins(log, employees):
    """Part 3: every employee with total successful and failed logins.

    LEFT join employees -> log counts, so employees who never appear in the log
    are kept. For them the count is genuinely 0 (zero attempts happened), which
    is why fillna(0) is correct here and nowhere else.
    """
    counts = login_counts_by_user(log)
    result = employees[["UserName", "EmployeeName"]].merge(counts, on="UserName", how="left")
    for col in ["SuccessfulLogins", "FailedLogins"]:
        result[col] = result[col].fillna(0).astype(int)
    result = result[["UserName", "EmployeeName", "SuccessfulLogins", "FailedLogins"]]
    result = result.sort_values(["SuccessfulLogins", "UserName"], ascending=[False, True])
    csv_name = save_csv(result, "employee_logins.csv")

    no_logins = (result["SuccessfulLogins"] + result["FailedLogins"] == 0).sum()
    lines = [
        "## Part 3 — Employee analysis",
        "",
        "### Logins per employee",
        "",
        f"**Rows in [{csv_name}]({csv_name}):** {len(result):,} "
        "(one per employee in employee_data.csv)",
        "",
        f"{no_logins:,} of those employees have no login attempts at all (shown as 0).",
        "",
        "Top 10 by successful logins:",
        "",
        md_table(result.head(10)),
    ]
    return "\n".join(lines)


def part3_failure_rates(log):
    """Part 3: failure rate for every username in the log (employee or not)."""
    rates = login_counts_by_user(log)
    rates["FailureRate"] = rates["FailedLogins"] / rates["TotalAttempts"]
    rates = rates.sort_values(
        ["FailureRate", "TotalAttempts", "UserName"], ascending=[False, False, True]
    )
    save_csv(rates, "username_failure_rates.csv")
    top = rates.head(15).reset_index(drop=True)

    # Chart: horizontal bars, highest at the top, #1 highlighted.
    chart_path = CHART_DIR / "failure_rate_top15.png"
    CHART_DIR.mkdir(exist_ok=True)
    colors = ["#C44E52"] + ["#4C72B0"] * (len(top) - 1)
    fig, ax = plt.subplots(figsize=(9, 6))
    ax.barh(top["UserName"], top["FailureRate"] * 100, color=colors)
    ax.invert_yaxis()
    ax.set_xlim(0, 128)
    ax.set_xlabel("Failure rate (% of attempts that failed)")
    ax.set_title("Top 15 usernames by login failure rate")
    for y, (rate, n) in enumerate(zip(top["FailureRate"], top["TotalAttempts"])):
        ax.text(rate * 100 + 1, y, f"{rate:.1%}  ({n:,} attempts)", va="center", fontsize=8)
    fig.tight_layout()
    fig.savefig(chart_path, dpi=150)
    plt.close(fig)

    shown = top.assign(FailureRate=(top["FailureRate"] * 100).map("{:.2f}%".format))
    shown.insert(0, "Rank", range(1, len(shown) + 1))
    lines = [
        "### Username failure rates (top 15)",
        "",
        f"Failure rate = failed ÷ total attempts, for all {len(rates):,} usernames in the log, "
        "whether or not they match an employee. "
        "Full list: [username_failure_rates.csv](username_failure_rates.csv).",
        "",
        md_table(shown[["Rank", "UserName", "TotalAttempts", "SuccessfulLogins",
                        "FailedLogins", "FailureRate"]]),
        "",
        f"![Top 15 usernames by failure rate]({chart_path.relative_to(REPO_DIR).as_posix()})",
    ]
    return "\n".join(lines)


def part3_post_termination_logins(log, employees):
    """Part 3: logins dated one day or more after the employee's EndDate.

    INNER join log -> employees (only employees have an EndDate). Employees with
    a blank EndDate have End = NaT; the comparison is False for them, so they
    are never treated as terminated.
    """
    joined = log.merge(employees[["UserName", "EmployeeName", "End"]], on="UserName", how="inner")
    after = joined[(joined["LoginDate"] - joined["End"]).dt.days >= 1]
    result = (
        after.rename(columns={"End": "EndDate"})
        [["LogEntry", "UserName", "EmployeeName", "EndDate", "LoginDate", "LoginSuccess"]]
        .sort_values("LogEntry")
    )
    csv_name = save_csv(result.drop(columns="UserName"), "post_termination_logins.csv")

    summary = (
        result.groupby(["UserName", "EmployeeName", "EndDate"])
        .agg(
            Logins=("LogEntry", "size"),
            Successful=("LoginSuccess", lambda s: int((s == "Success").sum())),
            Failed=("LoginSuccess", lambda s: int((s == "Failure").sum())),
            FirstLogin=("LoginDate", "min"),
            LastLogin=("LoginDate", "max"),
        )
        .reset_index()
        .sort_values("Logins", ascending=False)
    )
    lines = [
        "### Logins after termination",
        "",
        "Logins whose Date is one day or more after the employee's EndDate. "
        "Employees with a blank EndDate (still employed) are never included.",
        "",
        f"**Logins after termination:** {len(result):,} "
        f"({(result['LoginSuccess'] == 'Success').sum():,} successful, "
        f"{(result['LoginSuccess'] == 'Failure').sum():,} failed), "
        f"by {result['UserName'].nunique()} terminated employees. "
        f"Full list (LogEntry, EmployeeName, EndDate, LoginDate, LoginSuccess; "
        f"sorted by LogEntry): [{csv_name}]({csv_name}).",
        "",
        "Summary by employee:",
        "",
        md_table(summary),
    ]
    return "\n".join(lines)


def part3_inactive_accounts(log, employees):
    """Part 3: active (not terminated) employees with >= 1 login, idle 30+ days.

    Not terminated = blank EndDate (NaT). INNER join to each user's last login,
    so employees who never logged in are excluded, as the question asks.
    """
    last_login = log.groupby("UserName")["LoginDate"].max().rename("LastLoginDate")
    active = employees[employees["End"].isna()][["UserName"]]
    result = active.merge(last_login, left_on="UserName", right_index=True, how="inner")
    result["TimeToLogin"] = (AS_OF - result["LastLoginDate"]).dt.days
    result = result[result["TimeToLogin"] >= 30].sort_values(
        ["TimeToLogin", "UserName"], ascending=[False, True]
    )
    lines = [
        "### Inactive accounts (not terminated, no login for 30+ days)",
        "",
        f"As of {AS_OF:%B %-d, %Y}. Only employees with a blank EndDate and at least one "
        f"login in the data ({len(active.merge(last_login, left_on='UserName', right_index=True)):,} "
        "employees) are considered. TimeToLogin = days since last login.",
        "",
        f"**Accounts idle 30+ days:** {len(result):,}",
        "",
        md_table(result[["UserName", "LastLoginDate", "TimeToLogin"]]),
    ]
    return "\n".join(lines)


def part3_non_employee_logins(log, employees):
    """Part 3: attempts by usernames that are not in employee_data.csv (anti-join)."""
    outside = log[~log["UserName"].isin(employees["UserName"])]
    succeeded = (outside["LoginSuccess"] == "Success").sum()
    failed = (outside["LoginSuccess"] == "Failure").sum()
    by_user = outside["UserName"].value_counts().rename_axis("UserName").reset_index(name="Attempts")
    by_country = (
        outside[outside["LoginSuccess"] == "Failure"]["Country"]
        .value_counts()
        .rename_axis("Country")
        .reset_index(name="FailedAttempts")
    )
    lines = [
        "### Logins by usernames not in the employee file",
        "",
        f"**Attempts with no matching employee username:** {len(outside):,}",
        "",
        f"**Succeeded:** {succeeded:,}  ",
        f"**Failed:** {failed:,}",
        "",
        "Usernames involved:",
        "",
        md_table(by_user),
        "",
        "Failed attempts by country:",
        "",
        md_table(by_country),
    ]
    return "\n".join(lines)


def part4_data_integrity(log, employees):
    """Part 4: missing LogEntry IDs, and whose activity vanishes when they do.

    Approach for "who deleted the records": every gap in LogEntry happened on a
    specific day (the day of the attempt just before the gap). If one person's
    records were removed, that person should show no activity on exactly those
    days while being active on ordinary days. For each username we compare the
    share of gap days they were active vs. the share of other days they were active.
    """
    log = log.sort_values("LogEntry").reset_index(drop=True)
    ids = log["LogEntry"]

    # Every ID between min and max that is absent from the log
    full = pd.RangeIndex(ids.min(), ids.max() + 1)
    missing = pd.DataFrame({"MissingLogEntry": full.difference(ids)}).sort_values("MissingLogEntry")
    save_csv(missing, "missing_log_entries.csv")

    # Gaps: rows whose next LogEntry jumps by more than 1
    next_id = ids.shift(-1)
    gaps = log[(next_id - ids) > 1].assign(Missing=lambda d: (next_id[d.index] - d["LogEntry"] - 1).astype(int))
    missing_by_day = gaps.groupby("Date")["Missing"].sum()
    gap_dates = missing_by_day.index

    # Per-user activity on gap days vs. all other days in the log's date range
    daily = log.groupby(["UserName", "Date"]).size().unstack(fill_value=0)
    on_gap = daily.columns.isin(gap_dates)
    active = daily > 0
    users = pd.DataFrame({
        "ActiveOnOtherDays": active.loc[:, ~on_gap].mean(axis=1),
        "ActiveOnGapDays": active.loc[:, on_gap].mean(axis=1),
        "AvgAttemptsOtherDays": daily.loc[:, ~on_gap].mean(axis=1),
        "AvgAttemptsGapDays": daily.loc[:, on_gap].mean(axis=1),
    })
    users["Drop"] = users["ActiveOnOtherDays"] - users["ActiveOnGapDays"]
    users = users.sort_values("Drop", ascending=False)
    candidate = users.index[0]
    cand_name = employees.set_index("UserName")["EmployeeName"].get(candidate, "(not in employee file)")
    cand = users.loc[candidate]
    # Chance an independently-behaving user with this activity rate misses every gap day
    chance = (1 - cand["ActiveOnOtherDays"]) ** len(gap_dates)

    def pct(v):
        return f"{v:.0%}"

    top = users.head(5).reset_index()
    top_shown = pd.DataFrame({
        "UserName": top["UserName"],
        "Active on other days": top["ActiveOnOtherDays"].map(pct),
        "Active on gap days": top["ActiveOnGapDays"].map(pct),
        "Avg attempts/day (other)": top["AvgAttemptsOtherDays"].map("{:.1f}".format),
        "Avg attempts/day (gap)": top["AvgAttemptsGapDays"].map("{:.1f}".format),
    })

    cand_daily = daily.loc[candidate]
    gap_table = pd.DataFrame({
        "Date": gap_dates,
        "Day": pd.to_datetime(gap_dates).day_name(),
        "MissingLogEntries": missing_by_day.values,
        f"{candidate} attempts": [int(cand_daily.get(d, 0)) for d in gap_dates],
    })

    # Chart: candidate's daily attempts over the whole period, gap days marked
    all_days = pd.date_range(log["LoginDate"].min(), log["LoginDate"].max())
    series = cand_daily.reindex(all_days.strftime("%Y-%m-%d"), fill_value=0)
    chart_path = CHART_DIR / "missing_records_vs_candidate.png"
    CHART_DIR.mkdir(exist_ok=True)
    fig, ax = plt.subplots(figsize=(11, 4.5))
    ax.bar(all_days, series.values, width=1.0, color="#4C72B0", label=f"{candidate} login attempts")
    gap_ts = pd.to_datetime(gap_dates)
    ax.bar(gap_ts, missing_by_day.values, width=1.0, color="#C44E52",
           label="Missing LogEntry IDs that day")
    ax.set_title(f"{candidate}'s daily login attempts vs. days with missing log records")
    ax.set_ylabel("Count per day")
    ax.legend(loc="upper right")
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(chart_path, dpi=150)
    plt.close(fig)

    lines = [
        "## Part 4 — Data integrity",
        "",
        f"**Missing LogEntry numbers:** {len(missing):,} "
        f"(IDs run {ids.min():,}–{ids.max():,}: {len(full):,} expected, {len(ids):,} present). "
        "Full list: [missing_log_entries.csv](missing_log_entries.csv).",
        "",
        f"They fall in {len(gaps):,} separate gaps, all on just {len(gap_dates)} days.",
        "",
        "### Whose activity disappears on the gap days",
        "",
        "For each username: the share of days they logged in at all, on gap days vs. on every "
        "other day. Top 5 by drop:",
        "",
        md_table(top_shown),
        "",
        f"**Strongest candidate:** {candidate} ({cand_name}) — active on "
        f"{cand['ActiveOnOtherDays']:.0%} of ordinary days (about "
        f"{cand['AvgAttemptsOtherDays']:.1f} attempts/day) but on {cand['ActiveOnGapDays']:.0%} "
        f"of the {len(gap_dates)} gap days. If {candidate}'s absences were random, the chance of "
        f"missing all {len(gap_dates)} gap days would be about 1 in {1 / chance:,.0f}.",
        "",
        "Gap days in detail:",
        "",
        md_table(gap_table),
        "",
        f"![{candidate} daily attempts vs. missing records]({chart_path.relative_to(REPO_DIR).as_posix()})",
    ]
    return "\n".join(lines)


# Company closed on these 2022 holidays (from the handout).
HOLIDAYS = {
    "Memorial Day": "2022-05-30",
    "Independence Day": "2022-07-04",
    "Labor Day": "2022-09-05",
    "Thanksgiving": "2022-11-24",
}


def part5_holidays(log):
    """Part 5: holiday login activity vs. a baseline.

    Baseline (chosen): the average number of attempts on the SAME weekday on
    ordinary (non-holiday) days in the data, e.g. Memorial Day vs. an average
    Monday. Days with no attempts count as 0 attempts. The average Sunday is
    also reported as a "closed day" reference point.
    """
    holiday_dates = pd.to_datetime(list(HOLIDAYS.values()))
    all_days = pd.date_range(log["LoginDate"].min(), log["LoginDate"].max())
    per_day = log.groupby("LoginDate").size().reindex(all_days, fill_value=0)
    ordinary = per_day[~per_day.index.isin(holiday_dates)]
    weekday_avg = ordinary.groupby(ordinary.index.dayofweek).mean()
    weekday_n = ordinary.groupby(ordinary.index.dayofweek).size()
    sunday_avg = weekday_avg[6]

    rows = []
    for name, date in HOLIDAYS.items():
        d = pd.Timestamp(date)
        day = log[log["LoginDate"] == d]
        attempts = len(day)
        failed = int((day["LoginSuccess"] == "Failure").sum())
        baseline = weekday_avg[d.dayofweek]
        rows.append({
            "Holiday": name,
            "Date": d,
            "DayOfWeek": d.day_name(),
            "ActualAttempts": attempts,
            "SuccessfulAttempts": attempts - failed,
            "FailedAttempts": failed,
            "FailureRate": round(failed / attempts * 100, 2) if attempts else None,
            "DistinctUsers": day["UserName"].nunique(),
            "Baseline_SameWeekdayAvg": round(baseline, 2),
            "BaselineDaysAveraged": int(weekday_n[d.dayofweek]),
            "ActualAsPctOfBaseline": round(attempts / baseline * 100, 2),
            "Reference_SundayAvg": round(sunday_avg, 2),
        })
    summary = pd.DataFrame(rows)
    summary, breakdown_lines = part5_holiday_breakdown(log, summary)
    csv_name = save_csv(summary, "holiday_summary.csv")

    # Chart: one group per holiday, actual vs. same-weekday baseline side by side
    chart_path = CHART_DIR / "holidays_vs_baseline.png"
    CHART_DIR.mkdir(exist_ok=True)
    x = range(len(summary))
    width = 0.38
    fig, ax = plt.subplots(figsize=(9, 5))
    b1 = ax.bar([i - width / 2 for i in x], summary["Baseline_SameWeekdayAvg"], width,
                color="#BBBBBB", label="Baseline: average same weekday (non-holiday)")
    b2 = ax.bar([i + width / 2 for i in x], summary["ActualAttempts"], width,
                color="#4C72B0", label="Actual attempts on the holiday")
    for bars in (b1, b2):
        for bar in bars:
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height(),
                    f"{bar.get_height():,.0f}", ha="center", va="bottom", fontsize=8)
    ax.set_xticks(list(x))
    ax.set_xticklabels([f"{h}\n{d:%a %b %-d}" for h, d in zip(summary["Holiday"], summary["Date"])])
    ax.set_ylabel("Login attempts")
    ax.set_title("Holiday login attempts vs. a normal day of the same weekday")
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.legend(loc="upper right")
    ax.set_ylim(0, summary[["ActualAttempts", "Baseline_SameWeekdayAvg"]].max().max() * 1.2)
    fig.tight_layout()
    fig.savefig(chart_path, dpi=150)
    plt.close(fig)

    shown = summary.assign(
        Date=summary["Date"].dt.strftime("%Y-%m-%d"),
        FailureRate=summary["FailureRate"].map("{:.2f}%".format),
        Baseline_SameWeekdayAvg=summary["Baseline_SameWeekdayAvg"].map("{:,.0f}".format),
        ActualAsPctOfBaseline=summary["ActualAsPctOfBaseline"].map("{:.1f}%".format),
    )[["Holiday", "Date", "DayOfWeek", "ActualAttempts", "Baseline_SameWeekdayAvg",
       "ActualAsPctOfBaseline", "FailureRate", "DistinctUsers"]]
    lines = [
        "## Part 5 — Holidays",
        "",
        "**Expectation:** the company is closed, so each holiday should have far fewer "
        "login attempts than a normal day of the same weekday — roughly weekend levels "
        f"(an average Sunday has {sunday_avg:,.0f} attempts).",
        "",
        "**Baseline used:** average attempts on the same weekday across all non-holiday days "
        "in the data (May 1 – Nov 30, 2022).",
        "",
        md_table(shown),
        "",
        f"Full results, including successes/failures and the Sunday reference: [{csv_name}]({csv_name}).",
        "",
        f"![Holiday logins vs. baseline]({chart_path.relative_to(REPO_DIR).as_posix()})",
        "",
    ] + breakdown_lines
    return "\n".join(lines)


def part5_holiday_breakdown(log, summary):
    """Part 5 follow-up (requested by the agent): who, where and when the holiday
    failures came from, and whether the attacker ever got in.

    Adds per-holiday columns to the summary, and writes a detailed breakdown
    for the holiday that is furthest above its baseline.
    """
    extra = []
    for d in summary["Date"]:
        fails = log[(log["LoginDate"] == d) & (log["LoginSuccess"] == "Failure")]
        top_user = fails["UserName"].value_counts()
        top_country = fails["Country"].value_counts()
        extra.append({
            "TopFailedUser": top_user.index[0] if len(top_user) else None,
            "TopFailedUserFailures": int(top_user.iloc[0]) if len(top_user) else 0,
            "TopFailedCountry": top_country.index[0] if len(top_country) else None,
            "TopFailedCountryFailures": int(top_country.iloc[0]) if len(top_country) else 0,
        })
    summary = pd.concat([summary, pd.DataFrame(extra)], axis=1)

    # Detail for the anomalous holiday
    odd = summary.loc[summary["ActualAsPctOfBaseline"].idxmax()]
    day = log[log["LoginDate"] == odd["Date"]]
    fails = day[day["LoginSuccess"] == "Failure"]
    target = odd["TopFailedUser"]
    attack = fails[fails["UserName"] == target]

    by_user = fails["UserName"].value_counts().rename_axis("UserName").reset_index(name="FailedAttempts")
    by_country = fails["Country"].value_counts().rename_axis("Country").reset_index(name="FailedAttempts")
    by_hour = (
        pd.to_datetime(fails["LoginTime"], format="%H:%M:%S").dt.hour
        .value_counts().sort_index().rename_axis("Hour").reset_index(name="FailedAttempts")
    )
    by_hour["Hour"] = by_hour["Hour"].map("{:02d}:00".format)

    # Did the attacking source ever get in? Any success, on any date, from the
    # IP addresses used against the target that day.
    attack_ips = set(attack["IPAddress"])
    from_attack_ips = log[log["IPAddress"].isin(attack_ips)]
    ip_successes = from_attack_ips[from_attack_ips["LoginSuccess"] == "Success"]
    target_successes = log[(log["UserName"] == target) & (log["LoginSuccess"] == "Success")]

    first, last = attack["LoginTime"].min(), attack["LoginTime"].max()
    lines = [
        f"### Breakdown of {odd['Holiday']} failures",
        "",
        f"Of {len(fails):,} failed attempts on {odd['Date']:%B %-d}, "
        f"**{len(attack):,} targeted one account, {target}**, from "
        f"{attack['IPAddress'].nunique():,} IP addresses in "
        f"{', '.join(attack['Country'].unique())}, between {first} and {last}.",
        "",
        "Failed attempts by username (top 5):",
        "",
        md_table(by_user.head(5)),
        "",
        "Failed attempts by country:",
        "",
        md_table(by_country),
        "",
        "Failed attempts by hour:",
        "",
        md_table(by_hour),
        "",
        f"**Did the attacker get in?** Successful logins, on any date, from the "
        f"{len(attack_ips):,} IP addresses used against {target}: **{len(ip_successes):,}**. "
        f"{target}'s own successful logins in the data all came from: "
        f"{', '.join(sorted(target_successes['Country'].unique()))}.",
    ]
    return summary, lines


# Part 6 threshold: a pair is flagged if the two logins are more than
# MIN_MILES apart AND the implied speed is faster than anyone could drive.
MIN_MILES = 100        # below this, approximate IP geolocation / commuting noise
MAX_DRIVE_MPH = 70     # sustained driving speed; faster requires a flight
PLANE_MPH = 500        # commercial jet cruise, for reference on the chart
EARTH_RADIUS_MILES = 3958.8


def haversine_miles(lat1, lon1, lat2, lon2):
    """Great-circle distance in miles between two latitude/longitude points."""
    lat1, lon1, lat2, lon2 = (np.radians(v) for v in (lat1, lon1, lat2, lon2))
    a = (np.sin((lat2 - lat1) / 2) ** 2
         + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2)
    return 2 * EARTH_RADIUS_MILES * np.arcsin(np.sqrt(a))


def part6_travel_distance(log, employees):
    """Part 6: distance and time between each user's consecutive U.S. logins."""
    us = log[log["Country"] == "United States"].copy()
    us["Timestamp"] = pd.to_datetime(us["Date"] + " " + us["LoginTime"])
    us = us.sort_values(["UserName", "Timestamp", "LogEntry"])

    prev = us.groupby("UserName")[["LogEntry", "Timestamp", "State",
                                   "Latitude", "Longitude"]].shift()
    pairs = pd.DataFrame({
        "UserName": us["UserName"],
        "PrevLogEntry": prev["LogEntry"],
        "PrevLogin": prev["Timestamp"],
        "PrevState": prev["State"],
        "PrevLatitude": prev["Latitude"],
        "PrevLongitude": prev["Longitude"],
        "LogEntry": us["LogEntry"],
        "Login": us["Timestamp"],
        "State": us["State"],
        "Latitude": us["Latitude"],
        "Longitude": us["Longitude"],
    }).dropna(subset=["PrevLogEntry"])
    pairs["PrevLogEntry"] = pairs["PrevLogEntry"].astype(int)
    pairs["DistanceMiles"] = haversine_miles(pairs["PrevLatitude"], pairs["PrevLongitude"],
                                             pairs["Latitude"], pairs["Longitude"]).round(1)
    pairs["HoursElapsed"] = ((pairs["Login"] - pairs["PrevLogin"]).dt.total_seconds() / 3600).round(2)
    # Two attempts in the same second at different places: treat as 1 second apart
    hours = pairs["HoursElapsed"].clip(lower=1 / 3600)
    pairs["ImpliedMPH"] = (pairs["DistanceMiles"] / hours).round(1)
    pairs["SameDay"] = pairs["Login"].dt.date == pairs["PrevLogin"].dt.date

    def flag(mph):
        return pairs[(pairs["DistanceMiles"] > MIN_MILES) & (pairs["ImpliedMPH"] > mph)]

    flagged = flag(MAX_DRIVE_MPH).sort_values(["UserName", "Login"])
    names = employees.set_index("UserName")["EmployeeName"]
    flagged.insert(1, "EmployeeName", flagged["UserName"].map(names))
    # Write full date + time (save_csv's default date format would drop the time)
    csv_name = save_csv(
        flagged.assign(PrevLogin=flagged["PrevLogin"].dt.strftime("%Y-%m-%d %H:%M:%S"),
                       Login=flagged["Login"].dt.strftime("%Y-%m-%d %H:%M:%S")),
        "distance_flags.csv",
    )

    sensitivity = pd.DataFrame([
        {"Speed cutoff (mph)": mph, "Pairs flagged": len(f),
         "Users": f["UserName"].nunique(), "Same day": int(f["SameDay"].sum())}
        for mph in (60, MAX_DRIVE_MPH, 80) for f in [flag(mph)]
    ])
    by_user = (
        flagged.groupby(["UserName", "EmployeeName"], dropna=False)
        .agg(Pairs=("LogEntry", "size"),
             Routes=("State", lambda s: ", ".join(sorted(
                 set(flagged.loc[s.index, "PrevState"] + " → " + s)))),
             MinMiles=("DistanceMiles", "min"), MaxMiles=("DistanceMiles", "max"),
             MinHours=("HoursElapsed", "min"), MaxMPH=("ImpliedMPH", "max"))
        .reset_index()
    )
    moved = pairs[pairs["DistanceMiles"] > 0]
    same_day_moves = int((moved["SameDay"]).sum())

    # Chart: every pair where the location changed, flagged pairs in red
    chart_path = CHART_DIR / "travel_distance_vs_time.png"
    CHART_DIR.mkdir(exist_ok=True)
    fig, ax = plt.subplots(figsize=(9, 5.5))
    ordinary = moved.drop(flagged.index, errors="ignore")
    ax.scatter(ordinary["HoursElapsed"], ordinary["DistanceMiles"], s=4, alpha=0.15,
               color="#999999", label=f"Ordinary pairs where location changed ({len(ordinary):,})")
    ax.scatter(flagged["HoursElapsed"], flagged["DistanceMiles"], s=22, color="#C44E52",
               label=f"Flagged pairs ({len(flagged):,})", zorder=3)
    hrs = np.logspace(np.log10(0.05), np.log10(moved["HoursElapsed"].max()), 200)
    ax.plot(hrs, hrs * MAX_DRIVE_MPH, "--", color="#C44E52", lw=1,
            label=f"Threshold: {MAX_DRIVE_MPH} mph (faster than driving)")
    ax.plot(hrs, hrs * PLANE_MPH, ":", color="#333333", lw=1,
            label=f"{PLANE_MPH} mph (commercial jet)")
    ax.axhline(MIN_MILES, color="#C44E52", lw=0.8, alpha=0.5)
    ax.set_xscale("log")
    ax.set_ylim(0, moved["DistanceMiles"].max() * 1.1)
    ax.set_xlabel("Hours since previous login (log scale)")
    ax.set_ylabel("Distance from previous login (miles)")
    ax.set_title("Consecutive U.S. logins by the same user: distance vs. time")
    ax.legend(loc="upper left", fontsize=8)
    fig.tight_layout()
    fig.savefig(chart_path, dpi=150)
    plt.close(fig)

    lines = [
        "## Part 6 — Travel distance",
        "",
        "U.S. logins only. Each username's attempts are sorted by time and every consecutive "
        "pair is compared. Distance is the great-circle (haversine) distance between the two "
        "latitude/longitude points.",
        "",
        f"**Expectation:** consecutive logins should be no farther apart than the user could "
        f"drive in the time between them.",
        "",
        f"**Flagged if:** more than {MIN_MILES} miles apart (smaller moves are within the "
        f"error of approximate IP geolocation) **and** an implied speed above "
        f"{MAX_DRIVE_MPH} mph (faster than anyone can drive, so the move would need a flight).",
        "",
        f"**Consecutive pairs compared:** {len(pairs):,} ({len(moved):,} with any change in location; "
        f"{same_day_moves:,} of those changes happened within a single day).",
        "",
        f"**Pairs flagged:** {len(flagged):,}  ",
        f"**Flagged pairs on the same day:** {int(flagged['SameDay'].sum()):,}",
        "",
        f"Full list: [{csv_name}]({csv_name}).",
        "",
        "Flagged pairs by user:",
        "",
        md_table(by_user),
        "",
        "Sensitivity to the speed cutoff (distance cutoff fixed at "
        f"{MIN_MILES} miles):",
        "",
        md_table(sensitivity),
        "",
        f"No pair in the data needs more than {pairs['ImpliedMPH'][pairs['DistanceMiles'] > MIN_MILES].max():,.0f} mph, "
        f"so none is faster than a commercial jet ({PLANE_MPH} mph).",
        "",
        f"![Distance vs. time between consecutive logins]({chart_path.relative_to(REPO_DIR).as_posix()})",
    ]
    return "\n".join(lines)


LONG_RUN = 10  # consecutive failures well beyond ordinary typos (typical lockout is 3-5)


def part7_failure_runs(log):
    """Part 7 (own exploration): runs of consecutive failed logins per user.

    A run is an unbroken series of failures by one username, ended by that
    user's next attempt. Normal behavior is a run of 1-3 (a mistyped password).
    Long runs that still end in a success suggest the account was never locked.
    """
    log = log.sort_values(["UserName", "Date", "LoginTime", "LogEntry"]).reset_index(drop=True)
    log["Timestamp"] = pd.to_datetime(log["Date"] + " " + log["LoginTime"])
    failed = log["LoginSuccess"].eq("Failure")
    new_user = log["UserName"].ne(log["UserName"].shift())
    # A new run starts at each new user, or right after a non-failure
    log["Run"] = (new_user | ~failed.shift(fill_value=False)).cumsum()

    fails = log[failed].assign(Row=lambda d: d.index)
    runs = fails.groupby("Run").agg(
        UserName=("UserName", "first"),
        Failures=("LogEntry", "size"),
        FirstFailure=("Timestamp", "min"),
        LastFailure=("Timestamp", "max"),
        LastFailureRow=("Row", "max"),
    )

    # Details only for the long runs (string work on every run would be slow)
    long_runs = runs[runs["Failures"] >= LONG_RUN].copy()
    in_long = fails[fails["Run"].isin(long_runs.index)]
    detail = in_long.groupby("Run").agg(
        IPs=("IPAddress", "nunique"),
        Countries=("Country", lambda s: ", ".join(sorted(s.unique()))),
        States=("State", lambda s: ", ".join(sorted(s.unique()))
                if s.nunique() <= 3 else f"{s.nunique()} different regions"),
    )
    long_runs = long_runs.join(detail)
    ip_sets = in_long.groupby("Run")["IPAddress"].agg(set)

    # What came next: the same user's next attempt, if any
    nxt = log.reindex(long_runs["LastFailureRow"] + 1).set_index(long_runs.index)
    same_user = nxt["UserName"].eq(long_runs["UserName"])
    long_runs["EndedIn"] = nxt["LoginSuccess"].where(same_user, "No later attempt")
    long_runs["NextAttempt"] = nxt["Timestamp"].where(same_user)
    long_runs["NextLogEntry"] = nxt["LogEntry"].where(same_user).astype("Int64")
    long_runs["NextState"] = nxt["State"].where(same_user)
    long_runs["NextIPUsedInRun"] = [
        (ip in ip_sets[r]) if ok else pd.NA
        for r, ip, ok in zip(long_runs.index, nxt["IPAddress"], same_user)
    ]
    long_runs["MinutesSpanned"] = ((long_runs["LastFailure"] - long_runs["FirstFailure"])
                                   .dt.total_seconds() / 60).round(1)

    known = {"Admin": "Part 3 (non-employee Admin account)",
             "EJeanneau51": "Part 5 (July 4 attack)"}
    long_runs["AlreadyCovered"] = long_runs["UserName"].map(known).fillna("")
    long_runs = long_runs.sort_values(["Failures", "FirstFailure"], ascending=[False, True])
    cols = ["UserName", "Failures", "FirstFailure", "LastFailure", "MinutesSpanned", "IPs",
            "Countries", "States", "EndedIn", "NextAttempt", "NextLogEntry", "NextState",
            "NextIPUsedInRun", "AlreadyCovered"]
    out = long_runs[cols].copy()
    for c in ["FirstFailure", "LastFailure", "NextAttempt"]:
        out[c] = out[c].dt.strftime("%Y-%m-%d %H:%M:%S")
    csv_name = save_csv(out, "failure_runs.csv")

    new = long_runs[long_runs["AlreadyCovered"] == ""]
    new_success_same_place = int(((new["EndedIn"] == "Success") & (new["NextIPUsedInRun"] == True)).sum())

    # Distribution of run lengths, with everything above 20 grouped
    lengths = runs["Failures"].clip(upper=21).value_counts().sort_index()
    dist = pd.DataFrame({"RunLength": lengths.index.map(lambda n: "21+" if n == 21 else str(n)),
                         "Runs": lengths.values})
    share_1_3 = (runs["Failures"] <= 3).mean()

    chart_path = CHART_DIR / "failure_run_lengths.png"
    CHART_DIR.mkdir(exist_ok=True)
    colors = ["#999999" if n < LONG_RUN else "#C44E52" for n in lengths.index]
    fig, ax = plt.subplots(figsize=(10, 4.8))
    ax.bar(dist["RunLength"], dist["Runs"], color=colors)
    ax.set_yscale("log")
    ax.set_xlabel("Consecutive failed attempts before the user's next attempt")
    ax.set_ylabel("Number of runs (log scale)")
    ax.set_title(f"Failure runs by length: grey = normal, red = {LONG_RUN}+ in a row")
    for x, v in zip(dist["RunLength"], dist["Runs"]):
        ax.text(x, v, f"{v:,}", ha="center", va="bottom", fontsize=7)
    ax.annotate("21+: Admin (1,277) and\nJuly 4 attack (8,444)", xy=("21+", 2),
                xytext=(10.2, 150), fontsize=8, arrowprops=dict(arrowstyle="->", lw=0.8))
    fig.tight_layout()
    fig.savefig(chart_path, dpi=150)
    plt.close(fig)

    shown = out.drop(columns=["NextLogEntry", "LastFailure", "Countries"])
    shown["NextIPUsedInRun"] = shown["NextIPUsedInRun"].map(
        lambda v: "" if pd.isna(v) else ("Yes" if v else "No"))
    lines = [
        "## Part 7 — Own exploration: runs of consecutive failed logins",
        "",
        "A *run* is an unbroken series of failed attempts by one username, ended by that "
        "user's next attempt. Every username and country is included.",
        "",
        f"**Runs found:** {len(runs):,}. {share_1_3:.1%} are 1–3 failures long (an ordinary "
        "mistyped password).",
        "",
        f"**Runs of {LONG_RUN}+ failures in a row:** {len(long_runs):,} — "
        f"{len(long_runs) - len(new):,} already covered in Parts 3/5 (Admin, July 4 attack), "
        f"**{len(new):,} new** across {new['UserName'].nunique()} users. "
        f"{new_success_same_place} of those {len(new)} ended in a successful login from an IP "
        "address used during the run itself.",
        "",
        f"Full list: [{csv_name}]({csv_name}).",
        "",
        md_table(shown),
        "",
        "Run-length distribution:",
        "",
        md_table(dist),
        "",
        f"![Failure run lengths]({chart_path.relative_to(REPO_DIR).as_posix()})",
    ]
    return "\n".join(lines)


def write_facts(sections):
    """Rewrite FACTS.md from scratch with every section the bot computed."""
    header = [
        "# FACTS",
        "",
        f"**Course/NetID:** {COURSE}, {NETID}",
        "",
        "_Generated by bot.py — do not edit by hand; rerun `python bot.py` instead._",
    ]
    FACTS_PATH.write_text("\n\n".join(["\n".join(header)] + sections) + "\n")


def main():
    log, employees = load_data()
    print(f"Course {COURSE}, NetID {NETID}")
    print(f"Loaded {len(log):,} login attempts and {len(employees):,} employees.")

    sections = [
        part2_basic_questions(log, employees),
        part3_employee_logins(log, employees),
        part3_failure_rates(log),
        part3_post_termination_logins(log, employees),
        part3_inactive_accounts(log, employees),
        part3_non_employee_logins(log, employees),
        part4_data_integrity(log, employees),
        part5_holidays(log),
        part6_travel_distance(log, employees),
        part7_failure_runs(log),
    ]

    write_facts(sections)
    print(f"Wrote {FACTS_PATH.name}")


if __name__ == "__main__":
    main()
