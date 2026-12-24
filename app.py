"""NHS waiting times dashboard. Run with: streamlit run app.py"""

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

DATA = Path(__file__).parent / "data" / "processed"
STANDARD = 92
MIN_LIST = 5000
BLUE, ORANGE, AQUA, GREY = "#257de0", "#f47230", "#00b894", "#c2c2c2"
INK, MUTED, GRID = "#191919", "#666666", "#e7e7e7"
ENGLAND, ALL = "England", "All specialties"

# label: (column, y-axis suffix, number format, is a higher value better)
MEASURES = {
    "Within 18 weeks (%)": ("pct_within_18", "%", ".1f", True),
    "Waiting more than 52 weeks": ("over_52_weeks", "", ",.0f", False),
    "Waiting list size": ("waiting", "", ",.0f", False),
    "Median wait (weeks)": ("median_weeks", "", ".1f", False),
    "92nd percentile wait (weeks)": ("p92_weeks", "", ".1f", False),
}
TABLE_COLUMNS = {
    "waiting": st.column_config.NumberColumn("Waiting", format="localized"),
    "pct_within_18": st.column_config.NumberColumn("Within 18 weeks", format="%.1f%%"),
    "pct_within_18_change_12m": st.column_config.NumberColumn(
        "Change over 12 months (points)", format="%+.1f"
    ),
    "over_52_weeks": st.column_config.NumberColumn("Over 52 weeks", format="localized"),
    "median_weeks": st.column_config.NumberColumn("Median (weeks)", format="%.1f"),
    "p92_weeks": st.column_config.NumberColumn("92nd percentile (weeks)", format="%.1f"),
}


@st.cache_data
def load(name: str) -> pd.DataFrame:
    frame = pd.read_parquet(DATA / f"{name}.parquet")
    for column in ("month", "last_month"):
        if column in frame:
            frame[column] = pd.to_datetime(frame[column])
    return frame


def series_for(trust: str, specialty: str) -> pd.DataFrame:
    """The monthly series for the chosen trust and specialty."""
    if trust == ENGLAND:
        if specialty == ALL:
            return load("england_monthly")
        frame = load("specialty_monthly")
        return frame[frame["specialty_name"] == specialty]
    if specialty == ALL:
        frame = load("provider_monthly")
        frame = frame[frame["provider_type"] == "NHS trust"]
        return frame[frame["provider_name"] == trust]
    frame = load("trust_specialty_monthly")
    return frame[(frame["provider_name"] == trust) & (frame["specialty_name"] == specialty)]


def base_layout(fig: go.Figure, height: int, suffix: str = "") -> go.Figure:
    fig.update_layout(
        height=height,
        margin={"l": 8, "r": 24, "t": 16, "b": 8},
        plot_bgcolor="white",
        paper_bgcolor="white",
        font={"family": "system-ui, Segoe UI, sans-serif", "size": 13, "color": INK},
        hovermode="x unified",
        legend={"orientation": "h", "y": 1.12, "x": 0},
    )
    fig.update_xaxes(showgrid=False, linecolor=GREY, tickfont_color=MUTED)
    fig.update_yaxes(
        gridcolor=GRID, zeroline=False, tickfont_color=MUTED, ticksuffix=suffix, automargin=True
    )
    return fig


def trend(lines: dict[str, pd.DataFrame], measure: str) -> go.Figure:
    column, suffix, number, _ = MEASURES[measure]
    fig = go.Figure()
    for (name, frame), color in zip(lines.items(), (BLUE, ORANGE), strict=False):
        # Missing months stay as gaps instead of being joined by a line.
        full = pd.date_range(frame["month"].min(), frame["month"].max(), freq="MS")
        values = frame.set_index("month")[column].reindex(full)
        fig.add_scatter(
            x=values.index,
            y=values,
            name=name,
            mode="lines",
            line={"color": color, "width": 2},
            connectgaps=False,
            hovertemplate=f"<b>%{{y:{number}}}{suffix}</b>",
        )
    base_layout(fig, 360, suffix)
    fig.update_xaxes(hoverformat="%B %Y", tickformat="%b %Y")
    if column == "pct_within_18":
        fig.add_hline(
            y=STANDARD,
            line={"color": MUTED, "width": 1.5, "dash": "6px,4px"},
            annotation={"text": f"Standard {STANDARD}%", "font_color": INK},
            annotation_position="top left",
        )
        fig.update_yaxes(range=[0, 100])
    else:
        fig.update_yaxes(rangemode="tozero")
    fig.update_layout(showlegend=len(lines) > 1)
    return fig


def bars(frame: pd.DataFrame, label: str, measure: str, highlight: str | None) -> go.Figure:
    column, suffix, number, _ = MEASURES[measure]
    frame = frame.iloc[::-1]
    names = frame[label].str.replace(r" NHS (Foundation )?Trust$", "", regex=True)
    fig = go.Figure(
        go.Bar(
            x=frame[column],
            y=names,
            orientation="h",
            marker={
                "color": [ORANGE if n == highlight else BLUE for n in frame[label]],
                "cornerradius": 4,
            },
            width=0.62,
            texttemplate=f"%{{x:{number}}}{suffix}",
            # Percentages go inside, so they never collide with the line marking the standard.
            textposition="inside" if suffix else "outside",
            insidetextanchor="end",
            insidetextfont_color="white",
            cliponaxis=False,
            hovertemplate=f"%{{y}}<br><b>%{{x:{number}}}{suffix}</b><extra></extra>",
        )
    )
    base_layout(fig, 60 + 28 * len(frame))
    fig.update_layout(hovermode="closest", margin_r=64)
    fig.update_yaxes(showgrid=False, showline=False, tickfont_color=INK, ticksuffix=" ")
    fig.update_xaxes(showgrid=True, gridcolor=GRID, ticksuffix=suffix, rangemode="tozero")
    if column == "pct_within_18":
        fig.add_vline(
            x=STANDARD,
            line={"color": MUTED, "width": 1.5, "dash": "6px,4px"},
            layer="below",
        )
        fig.add_annotation(
            x=STANDARD,
            y=1,
            yref="paper",
            yanchor="bottom",
            showarrow=False,
            text=f"Standard {STANDARD}%",
            font_color=INK,
        )
        fig.update_layout(margin_t=28)
        fig.update_xaxes(range=[0, 104])
    return fig


def show(fig: go.Figure, key: str) -> None:
    st.plotly_chart(fig, key=key, theme=None, config={"displayModeBar": False})


def tiles(frame: pd.DataFrame, latest: pd.Timestamp) -> None:
    """Latest values, each compared with the same month a year earlier."""
    by_month = frame.set_index("month")
    now = by_month.loc[latest]
    year_ago = latest - pd.DateOffset(years=1)
    before = by_month.loc[year_ago] if year_ago in by_month.index else None
    for box, (label, (column, suffix, number, higher_is_better)) in zip(
        st.columns(len(MEASURES)), MEASURES.items(), strict=True
    ):
        delta = None
        if before is not None:
            unit = " pts" if suffix else ""
            delta = f"{now[column] - before[column]:+{number}}{unit} in a year"
        color, note = "normal" if higher_is_better else "inverse", None
        if column == "waiting":
            # A list also shrinks when trusts stop submitting, so never call that good news.
            color, note = "off", "The reported list also shrinks when trusts do not submit data."
            if before is not None and "waiting_with_estimates" in frame:
                change = now["waiting_with_estimates"] - before["waiting_with_estimates"]
                delta = f"{change:+,.0f} in a year, adjusted"
                note = "Change uses NHS England's estimates for trusts that did not submit data."
        box.metric(
            label.replace(" (%)", ""),
            f"{now[column]:{number}}{suffix}",
            delta,
            delta_color=color,
            help=note,
        )


st.set_page_config(page_title="NHS waiting times", page_icon="🏥", layout="wide")
st.html("<style>.stMainBlockContainer {padding-top: 2.5rem;}</style>")

england = load("england_monthly")
providers = load("provider_monthly")
trusts = providers[providers["provider_type"] == "NHS trust"]
specialty_names = sorted(load("specialty_monthly")["specialty_name"].unique())
latest_month = england["month"].max()

st.title("NHS waiting times in England")
st.caption(
    f"People waiting for consultant-led treatment, {england['month'].min():%B %Y} to "
    f"{latest_month:%B %Y}. The NHS standard is that {STANDARD}% should wait 18 weeks or less."
)

left, middle, right = st.columns(3)
trust_choice = left.selectbox("Trust", [ENGLAND, *sorted(trusts["provider_name"].unique())])
specialty_choice = middle.selectbox("Specialty", [ALL, *specialty_names])
measure_choice = right.selectbox("Measure", list(MEASURES))
measure_column, _, _, higher_better = MEASURES[measure_choice]

selected = series_for(trust_choice, specialty_choice)
if selected.empty:
    st.info(f"{trust_choice} reported no patients waiting for {specialty_choice}.")
    st.stop()

selected_latest = selected["month"].max()
if selected_latest < latest_month:
    st.warning(
        f"No data after {selected_latest:%B %Y} for this selection. The figures below are for "
        "that month, not the latest one."
    )
tiles(selected, selected_latest)

overview, trust_tab, specialty_tab, quality = st.tabs(
    ["Trend", "Compare trusts", "Compare specialties", "About the data"]
)

with overview:
    st.subheader(f"{measure_choice}: {trust_choice}, {specialty_choice.lower()}")
    chart_lines = {trust_choice: selected}
    # Counts for one trust and for England do not belong on one scale; rates and weeks do.
    if trust_choice != ENGLAND and measure_column not in ("over_52_weeks", "waiting"):
        chart_lines[ENGLAND] = series_for(ENGLAND, specialty_choice)
    show(trend(chart_lines, measure_choice), "trend")
    if trust_choice == ENGLAND and specialty_choice == ALL:
        last = england.iloc[-1]
        st.info(
            f"Some trusts did not submit data. NHS England estimates the full list at "
            f"{last['waiting_with_estimates']:,.0f}, against {last['waiting']:,.0f} reported."
        )
    with st.expander("Show the numbers"):
        st.dataframe(
            selected.sort_values("month", ascending=False)[
                ["month", "waiting", "pct_within_18", "over_52_weeks", "median_weeks", "p92_weeks"]
            ],
            hide_index=True,
            column_config={
                "month": st.column_config.DateColumn("Month", format="MMM YYYY"),
                **TABLE_COLUMNS,
            },
        )

with trust_tab:
    minimum = MIN_LIST if specialty_choice == ALL else 500
    pool = trusts if specialty_choice == ALL else load("trust_specialty_monthly")
    if specialty_choice != ALL:
        pool = pool[pool["specialty_name"] == specialty_choice]
    current = pool[(pool["month"] == latest_month) & (pool["waiting"] >= minimum)]
    year_before = pool[pool["month"] == latest_month - pd.DateOffset(years=1)]
    current = current.merge(
        year_before[["provider_code", "pct_within_18"]],
        on="provider_code",
        how="left",
        suffixes=("", "_year_ago"),
    )
    current["pct_within_18_change_12m"] = (
        current["pct_within_18"] - current["pct_within_18_year_ago"]
    )
    current = current.sort_values(measure_column, ascending=not higher_better)
    st.subheader(f"{measure_choice}: {specialty_choice.lower()}, {latest_month:%B %Y}")
    st.caption(f"{len(current)} NHS trusts with at least {minimum:,} people waiting.")
    by_size = measure_column == "waiting"
    if len(current) > 20:
        st.markdown("**10 smallest lists**" if by_size else "**10 best**")
        show(bars(current.head(10), "provider_name", measure_choice, trust_choice), "best")
        st.markdown("**10 largest lists**" if by_size else "**10 worst**")
        lowest = current.tail(10).iloc[::-1]
        show(bars(lowest, "provider_name", measure_choice, trust_choice), "worst")
    elif len(current):
        show(bars(current, "provider_name", measure_choice, trust_choice), "all-trusts")
    with st.expander("Show all trusts", expanded=True):
        st.dataframe(
            current[["provider_name", *TABLE_COLUMNS]],
            hide_index=True,
            column_config={"provider_name": "Trust", **TABLE_COLUMNS},
        )

with specialty_tab:
    if trust_choice == ENGLAND:
        pool = load("specialty_monthly")
    else:
        pool = load("trust_specialty_monthly")
        pool = pool[pool["provider_name"] == trust_choice]
    current = pool[pool["month"] == selected_latest].sort_values(
        measure_column, ascending=not higher_better
    )
    st.subheader(f"{measure_choice}: {trust_choice}, {selected_latest:%B %Y}")
    show(bars(current, "specialty_name", measure_choice, specialty_choice), "specialties")
    with st.expander("Show the numbers"):
        columns = {k: v for k, v in TABLE_COLUMNS.items() if k in current}
        st.dataframe(
            current[["specialty_name", *columns]],
            hide_index=True,
            column_config={"specialty_name": "Specialty", **columns},
        )

with quality:
    st.markdown(
        """
- **Pathways, not people.** Someone waiting for two treatments is counted twice.
- **Community services** should no longer be reported from February 2024, so trust results before
  and after that date are not fully like for like.
- **Merged trusts** are shown under their current name for the whole period.
- **England and specialty figures** cover care commissioned in England. **Trust figures** include
  all of a trust's patients.
- **Median and 92nd percentile** are estimated from weekly counts, the method NHS England uses.
  Waits over 104 weeks are published as one group.
"""
    )
    st.subheader("Trusts missing from the latest month")
    st.caption(
        "Trusts that once had 5,000+ people waiting, are absent now, and have not merged. Those "
        "that left in early 2024 fit the change to community services. The others stopped sending "
        "data."
    )
    st.dataframe(
        load("trusts_not_submitting")[["provider_name", "last_month", "last_waiting"]],
        hide_index=True,
        column_config={
            "provider_name": "Trust",
            "last_month": st.column_config.DateColumn("Last month sent", format="MMM YYYY"),
            "last_waiting": st.column_config.NumberColumn("Waiting then", format="localized"),
        },
    )
    st.markdown(
        "Source: [NHS England RTT waiting times](https://www.england.nhs.uk/statistics/"
        "statistical-work-areas/rtt-waiting-times/), Open Government Licence v3.0. "
        "[Code on GitHub](https://github.com/Chika256/NHS-waiting-times-dashboard)."
    )
