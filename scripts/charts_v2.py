"""The two charts in spr-below-the-floor, redrawn in the new site design (December 28, 2026).

Follows ~/.claude/d4tp-process/CHARTS.md, "Rebuilding an older chart": only the look changes. Every number is
read from the same saved files scripts/build_update_chart.py used:
  data/processed/spr_2026_exchange_awards.csv, data/processed/trade_example_round_4.csv, data/reference/rounds.csv
The cover is an illustration and is not redrawn.

Each chart writes a PNG, a CSV and a .meta.json to posts/spr-below-the-floor/images/v2/.
Needs matplotlib and Pillow, which are not in this project's .venv:

    ~/PycharmProjects/laus/.venv/bin/python scripts/charts_v2.py
"""
import csv
import os
import sys
import textwrap
from datetime import date
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.expanduser("~/.claude/d4tp-process"))
import d4tp_chart_style as d4  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "posts" / "spr-below-the-floor" / "images" / "v2"
TYPES = ["Trading house", "Refiner", "Major trading arm", "Midstream"]      # color slots 1 to 4
MONTHS = dict(zip("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(),
                  "January February March April May June July August September October November December".split()))
METHOD = "https://github.com/Data4ThePeople/SPR_explainer/blob/main/DATASETS.md"
BOLD = {"fontweight": "semibold"}
d4.use()


def read(path):
    with (ROOT / "data" / path).open() as fh:
        return list(csv.DictReader(fh))


def mil(n):
    return f"{n / 1e6:.3f}".rstrip("0").rstrip(".")


def long_date(iso):
    d = date.fromisoformat(iso)
    return f"{d:%B} {d.day}, {d.year}"


def out(fig, stem, rows, **meta):
    d4.save(fig, OUT / f"{stem}.png")
    plt.close(fig)
    with (OUT / f"{stem}.csv").open("w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["date", "value", "series"])
        w.writerows(rows)
    d4.write_meta(OUT / stem, method_link=METHOD, **meta)


def awards(rounds, ledger):
    H = 1610
    fig = plt.figure(figsize=(8, H / d4.DPI), dpi=d4.DPI)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1600)
    ax.set_ylim(H, 0)
    ax.set_axis_off()
    x = 40
    for i, name in enumerate(TYPES):
        t = ax.text(x, 60, name, fontsize=d4.LABEL_PT, color=d4.SERIES_TEXT[i], va="center", **BOLD)
        x += t.get_window_extent(fig.canvas.get_renderer()).width + 55
    top = max(int(r["barrels"]) for r in ledger if r["round"] in ("4", "FY27-1"))
    x0, scale = 610, 840 / top
    y, rows = 170, []
    for rnd in ("4", "FY27-1"):
        meta = rounds[rnd]
        mine = sorted((r for r in ledger if r["round"] == rnd), key=lambda r: -int(r["barrels"]))
        taken, offered = sum(int(r["barrels"]) for r in mine), int(meta["offered_bbl"])
        ax.text(40, y, meta["release_name"].replace(" SPR Oil", ""), fontsize=d4.LABEL_PT, va="center", **BOLD)
        ax.text(40, y + 55, f"{mil(taken)} of {mil(offered)} million barrels offered ({taken / offered * 100:.1f}%), "
                            f"as of {long_date(meta['award_date'])}", fontsize=d4.NOTE_PT, color=d4.TEXT_MUTED, va="center")
        y += 140
        start = y - 42
        for r in mine:
            n = int(r["barrels"])
            slot = TYPES.index(r["type"])
            ax.barh(y, n * scale, left=x0, height=62, color=d4.SERIES[slot], linewidth=0)
            ax.text(x0 - 18, y, textwrap.fill(r["company"], 26), fontsize=d4.NOTE_PT, ha="right", va="center", linespacing=1.05)
            ax.text(x0 + n * scale + 14, y, mil(n), fontsize=d4.TICK_PT, va="center", **BOLD)
            rows.append((meta["award_date"], n, f"{meta['release_name']}: {r['company']} ({r['type']})"))
            y += 100
        ax.plot([x0, x0], [start, y - 58], color=d4.TEXT_MUTED, lw=1)
        y += 40
    out(fig, "01-newest-rounds", rows, title="Who borrowed oil in the two newest rounds", data_through="2026-10-28",
        source="U.S. Department of Energy award sheets and requests for proposals",
        caption="Million barrels awarded to each company, colored by type of company, which is our classification. These are "
                "loans: the oil is owed back with extra barrels. The department publishes barrels awarded, not delivered.",
        alt="Bar chart of million barrels awarded in two rounds of the Strategic Petroleum Reserve exchange, colored by type of "
            "company. In FY26 Release No. 4, 23.8 of 40 million offered: ExxonMobil 16, Macquarie 3.15, Atlantic Trading & "
            "Marketing (TotalEnergies) 2.45, Gunvor USA 1.35, Energy Transfer Crude Marketing 0.55, Trafigura 0.3. In FY27 "
            "Release No. 1, 16.75 of 17 million: Trafigura 4.875, Gunvor USA 4.6, Vitol 4.15, Macquarie 1.775, Phillips 66 1.35.")


def profit(rounds, ledger):
    meta = rounds["4"]
    ex = [r for r in read("processed/trade_example_round_4.csv") if r["priced_on"] == "bids due"]
    assert {r["date"] for r in ex} == {meta["bids_due"]}
    e = max(ex, key=lambda r: float(r["margin_delivery_contract"]))        # best lot and window
    sale, prem, later, cost, left, above = (float(e[k]) for k in (
        "sale_delivery_contract", "premium_pct", "return_price", "cost_to_return", "margin_delivery_contract",
        "breakeven_premium_delivery_pct"))
    assert abs(sale - cost - left) < 0.011 and abs((1 + prem / 100) * later - cost) < 0.011
    mine = [r for r in ledger if r["round"] == "4"]
    taken, offered = sum(int(r["barrels"]) for r in mine), int(meta["offered_bbl"])
    traders = sum(int(r["barrels"]) for r in mine if r["type"] == "Trading house")
    total = left * traders
    a, b = e["return_window"][:7].split("-")
    window = f"{MONTHS[a]} to {MONTHS[b]} {e['return_window'][-4:]}"

    H, L, R = 1690, 50, 1550
    fig = plt.figure(figsize=(8, H / d4.DPI), dpi=d4.DPI)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1600)
    ax.set_ylim(H, 0)
    ax.set_axis_off()

    def text(y, s, size=d4.TICK_PT, color=d4.TEXT, right=False, **kw):
        ax.text(R if right else L, y, s, fontsize=size, color=color, ha="right" if right else "left", va="center", **kw)

    def rule(y):
        ax.plot([L, R], [y, y], color=d4.GRID, lw=1.2)
    text(65, f"Round 4. Bids due {long_date(meta['bids_due'])}", d4.NOTE_PT, d4.TEXT_MUTED)
    text(120, f"Companies took {mil(taken)} million of the {mil(offered)} million barrels offered ({taken / offered * 100:.1f}%).", d4.NOTE_PT)
    y = 215
    for label, value, parts in (("Sell one barrel now", sale, [(sale, 0)]),
                                (f"Buy back 1 barrel + {prem:g}% extra", cost, [(later, 1), (cost - later, 2)]),
                                ("Left over", left, [(left, 3)])):
        text(y, label)
        text(y, f"${value:.2f}", right=True, **BOLD)
        at = L
        for v, slot in parts:
            w = v / sale * (R - L)
            ax.barh(y + 72, w, left=at, height=62, color=d4.SERIES[slot], linewidth=0)
            at += w
        y += 175
    rule(730)
    text(785, "Left over per barrel", color=d4.TEXT_MUTED)
    text(880, f"${left:.2f}", 40, d4.ACCENT, fontweight="bold")
    rule(965)
    text(1020, "How much higher the price on bid day was than")
    text(1075, f"the price for {window}")
    text(1020, f"{above:g}%", right=True, **BOLD)
    rule(1130)
    text(1185, "Extra oil the government asked for")
    text(1185, f"{prem:g}%", right=True, **BOLD)
    rule(1240)
    text(1295, "Estimated profit before transportation costs, if prices", color=d4.TEXT_MUTED)
    text(1350, "were locked in the day bids were due", color=d4.TEXT_MUTED)
    text(1450, f"${round(total / 1e6):,} million", 40, d4.ACCENT, fontweight="bold")
    text(1555, f"Trading companies borrowed {mil(traders)} million barrels, times ${left:.2f}.")
    text(1610, "The real figure could be much lower or higher.")
    day = meta["bids_due"]
    out(fig, "02-round-4-profit",
        [(day, sale, "Sell one barrel now, dollars"), (day, later, "Buy back 1 barrel, dollars"),
         (day, round(cost - later, 2), f"Buy back {prem:g}% extra, dollars"), (day, cost, "Buy back, total, dollars"),
         (day, left, "Left over per barrel, dollars"), (day, above, f"Bid-day price above price for {window}, percent"),
         (day, prem, "Extra oil the government asked for, percent"), (day, taken, "Barrels taken"), (day, offered, "Barrels offered"),
         (day, traders, "Barrels borrowed by trading companies"), (day, round(total), "Estimated profit, dollars")],
        title="The math on one borrowed barrel in the October round", data_through=day,
        source="U.S. Department of Energy award sheet and request for proposals; NYMEX WTI futures closes as relayed by Yahoo Finance",
        caption=f"Best lot and return window: {e['site']}, {MONTHS[e['delivery'][:3]]} {e['delivery'][-4:]} pickup, returned {window}, at the "
                "lowest premium allowed. Bids above the minimum would leave less. Sale price is the futures contract for the month "
                "after pickup. Leaves out shipping, crude quality, the bank guarantee and interest.",
        alt="Card showing the math of borrowing one barrel in round 4. Sell one barrel now: $88.43. Buy back 1 barrel plus 17.5% "
            "extra: $78.56. Left over per barrel: $9.87. The price on bid day was 32.3% higher than the price for November to "
            "December 2029. Estimated profit before transportation costs, if prices were locked in the day bids were due: $47 "
            "million, from 4.8 million barrels borrowed by trading companies times $9.87.")


def main():
    rounds = {r["round"]: r for r in read("reference/rounds.csv")}
    ledger = read("processed/spr_2026_exchange_awards.csv")
    awards(rounds, ledger)
    profit(rounds, ledger)


if __name__ == "__main__":
    main()
