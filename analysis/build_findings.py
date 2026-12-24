"""Write FINDINGS.md and its five charts. Every number comes from data/processed.

python -m analysis.build_findings
"""

import pandas as pd
from matplotlib.ticker import FuncFormatter

from analysis.style import BLUE, GREY, INK, MUTED, ORANGE, end_dot, month_axis, new_chart, plt
from ingest.config import PROCESSED_DIR, ROOT

CHARTS = ROOT / "docs" / "charts"
STANDARD = 92
SHORT = {
    "NHS Foundation Trust": "",
    "NHS Trust": "",
    "Teaching Hospitals": "Teaching",
    "University Hospitals": "Univ. Hospitals",
}


def table(name: str) -> pd.DataFrame:
    frame = pd.read_parquet(PROCESSED_DIR / f"{name}.parquet")
    return frame.assign(month=pd.to_datetime(frame["month"])) if "month" in frame else frame


def short_name(name: str) -> str:
    for long, brief in SHORT.items():
        name = name.replace(long, brief)
    return " ".join(name.replace(" ,", ",").split()).rstrip(",")


def month(value) -> str:
    return f"{value:%B %Y}"


def save(fig, name: str) -> None:
    fig.tight_layout()
    fig.savefig(CHARTS / f"{name}.png")
    plt.close(fig)


def share_within_18(england: pd.DataFrame) -> str:
    first, last = england.iloc[0], england.iloc[-1]
    fig, ax = new_chart(
        "More patients are within 18 weeks, but the target is far off",
        "Share of waiting patients who have waited 18 weeks or less, England",
    )
    ax.plot(england["month"], england["pct_within_18"], color=BLUE)
    ax.axhline(STANDARD, color=MUTED, lw=1.5, ls=(0, (6, 4)))
    ax.text(first["month"], STANDARD + 1, f"NHS standard {STANDARD}%", color=INK, va="bottom")
    for row, align in ((first, "left"), (last, "right")):
        end_dot(ax, row["month"], row["pct_within_18"], BLUE)
        ax.annotate(
            f"{row['pct_within_18']:.1f}%",
            (row["month"], row["pct_within_18"]),
            xytext=(0, 10),
            textcoords="offset points",
            ha=align,
            fontweight="bold",
        )
    ax.set_ylim(0, 100)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f}%"))
    month_axis(ax)
    save(fig, "1_within_18_weeks")
    rise = last["pct_within_18"] - first["pct_within_18"]
    return f"""## 1. More people are waiting under 18 weeks, but the NHS is still far from its target

![Share within 18 weeks](docs/charts/1_within_18_weeks.png)

**In {month(last["month"])}, {last["pct_within_18"]:.1f}% of people on the waiting list had waited
18 weeks or less, up from {first["pct_within_18"]:.1f}% in {month(first["month"])}.** That is
{rise:.1f} percentage points better (before rounding), but still {STANDARD - last["pct_within_18"]:.1f} points short of
the {STANDARD}% standard. The typical (median) wait fell from {first["median_weeks"]:.1f} to
{last["median_weeks"]:.1f} weeks."""


def long_waits(england: pd.DataFrame) -> str:
    first, last = england.iloc[0], england.iloc[-1]
    low = england.loc[england["over_52_weeks"].idxmin()]
    fig, ax = new_chart(
        "Year-long waits fell sharply, then started to rise again",
        "Patients waiting more than 52 weeks, England",
    )
    ax.fill_between(england["month"], england["over_52_weeks"], color=BLUE, alpha=0.1, lw=0)
    ax.plot(england["month"], england["over_52_weeks"], color=BLUE)
    for row, offset, align in (
        (first, (4, 8), "left"),
        (low, (0, -20), "center"),
        (last, (0, 12), "right"),
    ):
        end_dot(ax, row["month"], row["over_52_weeks"], BLUE)
        ax.annotate(
            f"{row['over_52_weeks']:,}",
            (row["month"], row["over_52_weeks"]),
            xytext=offset,
            textcoords="offset points",
            ha=align,
            fontweight="bold",
        )
    ax.set_ylim(0, 400_000)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v / 1000:.0f}K"))
    month_axis(ax)
    save(fig, "2_over_52_weeks")
    fall = 1 - last["over_52_weeks"] / first["over_52_weeks"]
    rebound = last["over_52_weeks"] / low["over_52_weeks"] - 1
    return f"""## 2. Year-long waits have dropped by two thirds, but they are creeping back up

![Patients waiting more than 52 weeks](docs/charts/2_over_52_weeks.png)

**The number of people waiting more than a year fell from {first["over_52_weeks"]:,} to
{last["over_52_weeks"]:,}, a drop of {fall:.0%}.** The lowest point was {low["over_52_weeks"]:,} in
{month(low["month"])}. Since then the number has risen by {rebound:.0%}, so the progress is not
yet secure."""


def reported_versus_estimated(england: pd.DataFrame, missing: pd.DataFrame) -> str:
    first, last = england.iloc[0], england.iloc[-1]
    fig, ax = new_chart(
        "More than half of the fall in the waiting list is missing data",
        "Waiting list, England, millions of pathways (axis starts at 6.8 million)",
    )
    series = (
        ("waiting_with_estimates", ORANGE, "With NHS estimates\nfor missing trusts"),
        ("waiting", BLUE, "As reported"),
    )
    for column, color, label in series:
        values = england[column] / 1e6
        ax.plot(england["month"], values, color=color, label=label.replace("\n", " "))
        end_dot(ax, last["month"], values.iloc[-1], color)
        ax.annotate(
            f"{values.iloc[-1]:.2f}m  {label}",
            (last["month"], values.iloc[-1]),
            xytext=(10, 0),
            textcoords="offset points",
            va="center",
            annotation_clip=False,
        )
    ax.set_ylim(6.8, 7.8)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.1f}m"))
    month_axis(ax)
    save(fig, "3_reported_vs_estimated")
    reported = 1 - last["waiting"] / first["waiting"]
    adjusted = 1 - last["waiting_with_estimates"] / first["waiting_with_estimates"]
    gap = last["waiting_with_estimates"] - last["waiting"]
    # Community services left the collection in early 2024, so only later gaps count here.
    absent = missing[pd.to_datetime(missing["last_month"]) >= "2024-06-01"]
    names = [n.split(" NHS ")[0] for n in absent["provider_name"]]
    return f"""## 3. More than half of the fall in the waiting list is missing data, not shorter queues

![Reported and estimated waiting list](docs/charts/3_reported_vs_estimated.png)

**The published list shrank by {reported:.1%}, but only by {adjusted:.1%} once NHS England's own
estimates for trusts that did not send data are added back.** In {month(last["month"])} the
reported total was {last["waiting"] / 1e6:.2f} million and the estimated total was
{last["waiting_with_estimates"] / 1e6:.2f} million, a gap of about {round(gap, -3):,.0f}.
{len(absent)} hospital trusts that were in the data earlier are absent from the latest month:
{", ".join(names[:-1])} and {names[-1]}."""


def trust_gap(ranking: pd.DataFrame, providers: pd.DataFrame) -> str:
    ranked = ranking.sort_values("pct_within_18")
    shown = pd.concat([ranked.head(8), ranked.tail(8)])
    fig, ax = new_chart(
        "Your trust makes a big difference",
        "Share within 18 weeks: 8 highest and 8 lowest NHS trusts",
        height=6.4,
    )
    colors = [ORANGE] * 8 + [BLUE] * 8
    positions = list(range(8)) + [i + 0.8 for i in range(8, 16)]
    ax.barh(positions, shown["pct_within_18"], height=0.62, color=colors)
    ax.set_yticks(positions, [short_name(n) for n in shown["provider_name"]], color=INK)
    for y, value in zip(positions, shown["pct_within_18"], strict=True):
        ax.text(
            value - 1, y, f"{value:.0f}%", va="center", ha="right", color="white", fontweight="bold"
        )
    ax.axvline(STANDARD, color=MUTED, lw=1.5, ls=(0, (6, 4)), zorder=0.9)
    ax.text(STANDARD - 1, 0, f"Standard {STANDARD}%", ha="right", va="center", color=INK)
    ax.set_ylim(-0.7, 17)
    ax.set_xlim(0, 104)
    ax.grid(axis="y", visible=False)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f}%"))
    save(fig, "4_trust_gap")
    latest = ranking["month"].iloc[0]
    met = int(ranking["meets_standard"].sum())
    low, high = ranking["pct_within_18"].quantile([0.1, 0.9])
    worst = ranking.loc[ranking["over_52_weeks"].idxmax()]
    all_long = providers.loc[providers["month"] == latest, "over_52_weeks"].sum()
    return f"""## 4. The trust you are referred to makes a big difference

![Highest and lowest trusts](docs/charts/4_trust_gap.png)

**Only {met} of the {len(ranking)} NHS trusts with at least 5,000 people waiting met the {STANDARD}%
standard in {month(latest)}.** Leaving out the top and bottom tenth, trusts range from {low:.0f}% to
{high:.0f}% within 18 weeks. Year-long waits are concentrated too: {worst["provider_name"]} alone
has {worst["over_52_weeks"]:,} of them, {worst["over_52_weeks"] / all_long:.0%} of the total across
all providers. Specialist and community trusts at the top treat a different mix of patients from
large general hospitals, so this is a prompt for questions, not a league table of quality."""


def specialty_gap(specialties: pd.DataFrame) -> str:
    latest = specialties["month"].max()
    now = specialties[specialties["month"] == latest].sort_values("pct_within_18")
    named = now[~now["specialty_name"].str.startswith("Other")]
    fig, ax = new_chart(
        "Oral surgery and ear, nose and throat are furthest behind",
        f"Share within 18 weeks by specialty, England, {month(latest)}",
        height=6.4,
    )
    lowest = set(named.head(5)["specialty_name"])
    colors = [ORANGE if n in lowest else GREY for n in named["specialty_name"]]
    ax.barh(named["specialty_name"], named["pct_within_18"], height=0.62, color=colors)
    for y, value in enumerate(named["pct_within_18"]):
        ax.text(
            value - 1,
            y,
            f"{value:.0f}%",
            va="center",
            ha="right",
            color=INK if colors[y] == GREY else "white",
            fontweight="bold",
        )
    ax.tick_params(axis="y", labelcolor=INK)
    ax.axvline(STANDARD, color=MUTED, lw=1.5, ls=(0, (6, 4)), zorder=0.9)
    ax.text(STANDARD - 1, 0, f"Standard {STANDARD}%", ha="right", va="center", color=INK)
    ax.set_xlim(0, 104)
    ax.set_ylim(-0.7, len(named) - 0.3)
    ax.grid(axis="y", visible=False)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f}%"))
    save(fig, "5_specialties")
    low, high = named.iloc[0], named.iloc[-1]
    most = named.loc[named["over_52_weeks"].idxmax()]
    share = most["over_52_weeks"] / now["over_52_weeks"].sum()
    return f"""## 5. Oral surgery and ear, nose and throat have the smallest share within 18 weeks

![Specialties](docs/charts/5_specialties.png)

**Only {low["pct_within_18"]:.0f}% of people waiting for {low["specialty_name"].lower()} are within 18
weeks, compared with {high["pct_within_18"]:.0f}% in {high["specialty_name"].lower()}.** The five
specialties in orange have the lowest shares. {most["specialty_name"].lower().capitalize()}
has the most year-long waits: {most["over_52_weeks"]:,}, or {share:.0%} of the England total, because it
is also the biggest queue ({most["waiting"]:,} people)."""


CAVEATS = """## What to keep in mind about the data

- **Pathways, not people.** One person waiting for two treatments is counted twice.
- **Missing trusts.** Some trusts did not submit in some months. Trust figures simply stop; only
  the England total has official estimates (finding 3).
- **A change in what is counted.** From February 2024, community service pathways should no longer
  be reported. Trust results on either side of that date are not fully like for like.
- **Unfinished waits.** These figures describe people still waiting, not how long treated patients
  waited in the end.
- **Medians are estimates.** NHS England publishes counts by whole week, so the median and 92nd
  percentile are interpolated inside a week, the same way NHS England does it.
- **Two bases.** England and specialty figures cover care commissioned in England. Trust figures
  include all of a trust's patients, so trust totals add up to slightly more.
- **Figures get revised.** NHS England updates past months, usually every six months.
"""


def main() -> None:
    CHARTS.mkdir(parents=True, exist_ok=True)
    england = table("england_monthly")
    start, end = england["month"].iloc[0], england["month"].iloc[-1]
    intro = f"""# 5 findings: NHS waiting times in England, {month(start)} to {month(end)}

Source: NHS England Referral to Treatment (RTT) statistics. This page is generated by
`python -m analysis.build_findings`, so every number comes directly from the data."""
    sections = [
        intro,
        share_within_18(england),
        long_waits(england),
        reported_versus_estimated(england, table("trusts_not_submitting")),
        trust_gap(table("trust_ranking"), table("provider_monthly")),
        specialty_gap(table("specialty_monthly")),
        CAVEATS,
    ]
    (ROOT / "FINDINGS.md").write_text("\n\n".join(sections), encoding="utf-8")


if __name__ == "__main__":
    main()
