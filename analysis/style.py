"""One look for every static chart."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt

BLUE, ORANGE, GREY = "#257de0", "#f47230", "#c2c2c2"
INK, MUTED, GRID = "#191919", "#666666", "#e7e7e7"

plt.rcParams.update(
    {
        "font.family": ["Segoe UI", "DejaVu Sans", "sans-serif"],
        "font.size": 11,
        "text.color": INK,
        "axes.labelcolor": MUTED,
        "axes.edgecolor": GREY,
        "axes.grid": True,
        "axes.axisbelow": True,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "grid.color": GRID,
        "grid.linewidth": 1,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "xtick.major.size": 0,
        "ytick.major.size": 0,
        "lines.linewidth": 2,
        "lines.solid_capstyle": "round",
        "savefig.dpi": 130,
        "savefig.facecolor": "white",
    }
)


def new_chart(title: str, subtitle: str, height: float = 4.6):
    """A figure whose title states the message and whose subtitle says what is plotted."""
    fig, ax = plt.subplots(figsize=(9, height))
    ax.set_title(title, loc="left", fontsize=14, fontweight="bold", pad=28)
    ax.text(0, 1.0, subtitle, transform=ax.transAxes, color=MUTED, va="bottom", fontsize=10.5)
    ax.yaxis.set_tick_params(pad=6)
    return fig, ax


def end_dot(ax, x, y, color):
    ax.plot([x], [y], "o", ms=8, color=color, mec="white", mew=2, clip_on=False, zorder=5)


def month_axis(ax) -> None:
    ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=(1, 7)))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.grid(axis="x", visible=False)
