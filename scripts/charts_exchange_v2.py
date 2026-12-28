"""The one chart in spr-exchange, redrawn in the new site design (December 28, 2026).

Follows ~/.claude/d4tp-process/CHARTS.md, "Rebuilding an older chart". The old picture was a screenshot of the petroleum
inventory tool, set to the Strategic Petroleum Reserve, with data through October 2, 2026. This draws the chart itself,
without the menus. Nothing is pulled from EIA: the weeks come from data/processed/eia_series.csv, cut at October 2, 2026,
with the tool's own week number, average and middle-half band. The look matches the inventory charts in
eia_data_visualizations (scripts/charts_v2.py). The cover is an illustration and is not redrawn.

    ~/PycharmProjects/laus/.venv/bin/python scripts/charts_exchange_v2.py     (from the repo root)

Writes a PNG, a CSV and a .meta.json to posts/spr-exchange/images/v2/.
"""
import csv
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import to_rgb

sys.path.insert(0, os.path.expanduser("~/.claude/d4tp-process"))
import d4tp_chart_style as d4  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "posts" / "spr-exchange" / "images" / "v2"
LAST = "2026-10-02"
BOLD = {"fontweight": "semibold"}
d4.use()


def must(name, got, want):
    if got != want:
        raise SystemExit(f"{name}: read {got}, published {want}")


def history():
    """Weekly stocks with the tool's week number: day of the year in sevens, capped at 52."""
    s = pd.read_csv(ROOT / "data" / "processed" / "eia_series.csv")
    s = s[(s.name == "spr_stocks_kbbl") & (s.period <= LAST)].sort_values("period")
    d = pd.DataFrame({"date": pd.to_datetime(s.period).values, "v": s.value.astype(float).values / 1000})
    d["year"] = d.date.dt.year
    d["week"] = ((d.date.dt.dayofyear - 1) // 7 + 1).clip(upper=52)
    must("last week", (str(d.date.iloc[-1].date()), int(d.week.iloc[-1]), round(d.v.iloc[-1], 1)), (LAST, 40, 283.0))
    must("peak", round(d.v.max(), 1), 726.6)
    return d


def avg_band(d):
    """Mean, 25th and 75th percentile of the years before 2026, by week. Gaps inside a year are filled in a straight line."""
    per = {}
    for _, g in d[d.year < 2026].groupby("year"):
        s = g.groupby("week").v.mean()
        for w, x in s.reindex(range(s.index.min(), s.index.max() + 1)).interpolate().items():
            per.setdefault(w, []).append(x)
    w = sorted(per)
    return np.array(w), *(np.array([f(per[k]) for k in w]) for f in
                          (np.mean, lambda a: np.quantile(a, .25), lambda a: np.quantile(a, .75)))


def inventory():
    d = history()
    aw, am, lo, hi = avg_band(d)
    fig = plt.figure(figsize=(8, 5.5), dpi=d4.DPI)
    ax = fig.add_axes([0.075, 0.13, 0.905, 0.63])

    def shade(k):          # older decades light, newer decades dark, so blue is only ever 2026
        t = (k - 1980) / 40
        return tuple((1 - t) * a + t * b for a, b in zip(to_rgb("#c3c9cf"), to_rgb(d4.TEXT_MUTED)))
    ax.fill_between(aw, lo, hi, color=d4.CONTEXT, alpha=0.22, lw=0, zorder=1)
    for y, g in d[d.year < 2026].groupby("year"):
        ax.plot(g.week, g.v, color=shade(y // 10 * 10), lw=1.1, zorder=2 + (y - 1980) / 100)
    ax.plot(aw, am, color=d4.TEXT, lw=2.4, ls=(0, (3, 2)), zorder=5, dash_capstyle="butt")
    now = d[d.year == 2026]
    ax.plot(now.week, now.v, color=d4.SERIES[0], lw=4, zorder=6)
    ax.plot(now.week.iloc[-1], now.v.iloc[-1], "o", ms=9, color=d4.SERIES[0], mec=d4.BG, mew=1.5, zorder=7)
    ax.annotate("2026", (now.week.iloc[-1], now.v.iloc[-1]), xytext=(4, 15), textcoords="offset points", fontsize=18,
                color=d4.SERIES_TEXT[0], fontweight="bold", va="center", zorder=8)
    ax.set_xlim(0.5, 52.5)
    ax.set_ylim(245, 752)
    ax.set_yticks(range(300, 701, 100))
    ax.set_xticks([1, 10, 20, 30, 40, 50])
    ax.set_xlabel("Week of year")
    r, x = fig.canvas.get_renderer(), 0.015
    for text, c in (("2026", d4.SERIES_TEXT[0]), ("Past average (dashed)", d4.TEXT), ("Middle half of past years (band)", d4.TEXT_MUTED)):
        t = fig.text(x, 0.95, text, color=c, fontsize=d4.NOTE_PT, va="center", **BOLD)
        x += t.get_window_extent(r).width / fig.bbox.width + 0.025
    for i, k in enumerate(range(1980, 2030, 10)):
        x = 0.015 + i * 0.105
        fig.text(x, 0.887, f"{k}s", fontsize=d4.NOTE_PT, color=d4.TEXT_MUTED, va="center")
        fig.add_artist(plt.Line2D([x, x + 0.078], [0.857] * 2, color=shade(k), lw=4, solid_capstyle="butt"))
    fig.text(0.015, 0.803, "Million barrels", fontsize=d4.NOTE_PT, color=d4.TEXT_MUTED, va="center")

    OUT.mkdir(parents=True, exist_ok=True)
    d4.save(fig, OUT / "01-spr-inventory.png")
    plt.close(fig)
    with (OUT / "01-spr-inventory.csv").open("w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["date", "value", "series"])
        w.writerows((t.date(), round(v, 3), f"{y}, week {k}") for t, v, y, k in d.itertuples(index=False))
        for name, a in (("Average of 1982 to 2025", am), ("25th percentile of 1982 to 2025", lo), ("75th percentile of 1982 to 2025", hi)):
            w.writerows((f"week {k}", round(float(v), 3), name) for k, v in zip(aw, a))
    d4.write_meta(
        OUT / "01-spr-inventory", title="The Strategic Petroleum Reserve by week, 1982 to 2026", width="wide",
        caption="Million barrels by week of the year, 1982 to 2026, through October 2, 2026. The blue line is 2026. A few weeks "
                "missing from 1982 and 1983 are filled in for the average and the band.",
        source="EIA Weekly Petroleum Status Report", data_through=LAST, cadence="weekly",
        method_link="https://github.com/Data4ThePeople/spr-exchange/blob/main/DATASETS.md",
        alt="Line chart of the Strategic Petroleum Reserve by week of the year, in million barrels, with one line per year since "
            "1982. Most years sit between 500 and 700 million. Past years are gray, with a dashed average near 590 million. The "
            "bold blue 2026 line starts near 415 million, falls from about week 13, and ends near 283 million at week 40, below "
            "every other year at that point except 1982.")


if __name__ == "__main__":
    inventory()
