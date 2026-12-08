"""Render results/payout_addresses_since_genesis.png from data/payouts.csv.gz."""
import datetime as dt
from collections import defaultdict
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from common import RESULTS, load_payouts

GROUPS = ["Unidentified miners", "Eligius", "BTCC", "OCEAN", "All other pools"]
def grp(p): return {"Unknown": GROUPS[0], "Eligius": GROUPS[1], "BTCC": GROUPS[2], "OCEAN": GROUPS[3]}.get(p, GROUPS[4])

ysets, msets = defaultdict(dict), defaultdict(set)
pool_ids, pool_blk, ever = defaultdict(set), defaultdict(int), set()
n_blocks = tip = 0
for h, ts, pool, ids in load_payouts():
    t = dt.datetime.fromtimestamp(ts, dt.UTC)
    for a in ids: ysets[t.year].setdefault(a, grp(pool))
    msets[(t.year, t.month)] |= ids
    pool_ids[pool] |= ids; pool_blk[pool] += 1; ever |= ids
    n_blocks += 1; tip = h; last_ts = t
years = sorted(ysets)
stack = {g: [sum(1 for v in ysets[y].values() if v == g) for y in years] for g in GROUPS}
ytot = [len(ysets[y]) for y in years]
months = sorted(msets)[:-1]  # drop the current, incomplete month
mvals = [len(msets[m]) for m in months]
mdates = [dt.datetime(y, m, 15) for y, m in months]

plt.rcParams.update({"font.family": "Inter", "font.size": 12})
BG, TXT, TXT2, TXT3, GRID = "#111214", "#efefef", "#9c9c9c", "#6f6f6f", "#2a2a2a"
COL = dict(zip(GROUPS, ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b"]))
fig = plt.figure(figsize=(18, 12.5), dpi=180, facecolor=BG)
axY = fig.add_axes([0.05, 0.40, 0.56, 0.255], facecolor=BG)
axM = fig.add_axes([0.05, 0.10, 0.56, 0.20], facecolor=BG)
axR = fig.add_axes([0.745, 0.17, 0.17, 0.485], facecolor=BG)

def clean(ax):
    for s in ax.spines.values(): s.set_visible(False)
    ax.tick_params(length=0, colors=TXT3, labelsize=10.5)
    ax.yaxis.grid(True, color=GRID, lw=0.9); ax.set_axisbelow(True)

# header
fig.text(0.05, 0.94, "Who has been paid for mining Bitcoin, since the genesis block?", fontsize=29, weight="bold", color=TXT)
fig.text(0.05, 0.905, f"Distinct coinbase (block-reward) payout addresses, blocks 0 – {tip:,} (Jan 2009 – {last_ts:%b %Y})", fontsize=15, color=TXT2)
kpis = [(f"{len(ever):,}", "distinct payout addresses\never, across all blocks"),
        (f"{len(set().union(*[set(ysets[y]) for y in years[:3]])):,}", "of them in 2009–2011,\nthe solo CPU/GPU mining era"),
        (f"{ytot[years.index(2021)]:,}", "addresses in all of 2021,\nthe lowest year on record"),
        (f"{n_blocks:,}", "blocks in the dataset;\nevery coinbase payout counted")]
for i, (v, l) in enumerate(kpis):
    x = 0.05 + i * 0.205
    fig.text(x, 0.815, v, fontsize=32, weight="bold", color=COL[GROUPS[0]] if i == 1 else TXT)
    fig.text(x, 0.802, l, fontsize=11.5, color=TXT2, va="top", linespacing=1.35)

# yearly stacked bars
x = range(len(years)); bot = [0] * len(years)
for g in GROUPS:
    axY.bar(x, stack[g], 0.68, bottom=bot, color=COL[g], edgecolor=BG, linewidth=1.2, label=g)
    bot = [a + b for a, b in zip(bot, stack[g])]
cur = len(years) - 1
axY.bar([cur], [ytot[cur]], 0.68, color="none", edgecolor=BG, hatch="////", linewidth=0)
for i, t in enumerate(ytot):
    axY.text(i, t + 900, f"{t:,}", ha="center", va="bottom", fontsize=10.5, weight="semibold", color=TXT)
axY.set_xticks(list(x)); axY.set_xticklabels([str(y) for y in years[:-1]] + [f"{years[-1]}*"], color=TXT2, fontsize=11)
axY.set_ylim(0, 78000); axY.set_xlim(-0.6, len(years) - 0.4)
axY.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{int(v/1000)}k" if v else "0"))
clean(axY)
axY.set_title("Distinct payout addresses per year, by who paid them", loc="left", color=TXT, fontsize=15, weight="semibold", pad=34)
axY.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=5, frameon=False, fontsize=11.5, labelcolor=TXT2,
           handlelength=1.1, handleheight=1.1, columnspacing=1.6, borderaxespad=0.3)

# monthly line, log scale
axM.fill_between(mdates, mvals, 1, color=COL[GROUPS[0]], alpha=0.18, linewidth=0)
axM.plot(mdates, mvals, color=COL[GROUPS[0]], lw=2)
axM.set_yscale("log"); axM.set_ylim(10, 30000); axM.set_xlim(mdates[0], mdates[-1])
axM.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}"))
clean(axM)
for d, lab in [(dt.datetime(2012, 11, 28), "halving"), (dt.datetime(2016, 7, 9), "halving"), (dt.datetime(2020, 5, 11), "halving"), (dt.datetime(2024, 4, 20), "halving")]:
    axM.axvline(d, color="#3a3a3a", lw=1, ls=(0, (3, 3)))
    axM.text(d, 19000, " " + lab, color=TXT3, fontsize=9, va="center")
axM.set_title("Distinct payout addresses per month (log scale)", loc="left", color=TXT, fontsize=15, weight="semibold", pad=10)

# right: all-time pools
rows = sorted(((p, len(s), pool_blk[p]) for p, s in pool_ids.items() if p != "Unknown"), key=lambda r: -r[1])[:14]
y = list(range(len(rows)))[::-1]; mx = max(r[1] for r in rows)
for yi, (p, n, nb) in zip(y, rows):
    c = COL.get(grp(p), COL[GROUPS[4]])
    axR.barh(yi, n, 0.62, color=c)
    axR.text(-mx * 0.04, yi, p, ha="right", va="center", fontsize=11.5, color=TXT2)
    axR.text(n + mx * 0.03, yi, f"{n:,}", va="center", fontsize=11, weight="semibold", color=TXT)
    axR.text(mx * 1.75, yi, f"{nb:,}", ha="right", va="center", fontsize=10.5, color=TXT3)
axR.set_xlim(0, mx * 1.75); axR.set_ylim(-0.6, len(rows) - 0.4); axR.axis("off")
axR.text(-mx * 0.95, len(rows) + 0.55, "Named pools, all time", fontsize=15, weight="semibold", color=TXT)
axR.text(0, len(rows) - 0.2, "PAYOUT ADDRESSES", fontsize=9.5, color=TXT3, weight="semibold")
axR.text(mx * 1.75, len(rows) - 0.2, "BLOCKS", fontsize=9.5, color=TXT3, weight="semibold", ha="right")
un = len(pool_ids["Unknown"])
axR.text(-mx * 0.95, -1.0, f"Not shown: unidentified miners,\n{un:,} addresses over {pool_blk['Unknown']:,} blocks\n(90% first paid in 2009–2012).",
         fontsize=10.5, color=TXT2, linespacing=1.4, va="top")

fig.text(0.05, 0.035, "Early solo miners mostly received each reward on a new key; pools later consolidated payouts to a handful of addresses. Eligius, BTCC and now OCEAN paid miners directly "
         "in the coinbase, which is why they stand out.", fontsize=11.5, color=TXT2)
fig.text(0.05, 0.013, f"Data: mempool.space API. Bare-pubkey (P2PK) outputs counted as their P2PKH address; multi-output coinbases before block 600,000 and all blocks the explorer "
         "could not parse were read from the raw transaction. *{years[-1]} to {last_ts:%b %-d}.", fontsize=9.5, color=TXT3)
RESULTS.mkdir(exist_ok=True)
fig.savefig(RESULTS / "payout_addresses_since_genesis.png", facecolor=BG)
print("wrote", RESULTS / "payout_addresses_since_genesis.png")
