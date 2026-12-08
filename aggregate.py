"""Count distinct payout addresses per day, month, year and pool. Writes CSVs to results/.

Months, days and years are UTC, by block timestamp. An address counts once per period.
"""
import csv
from collections import defaultdict
from datetime import datetime, timezone
from common import RESULTS, load_payouts

def write(name, header, rows):
    with open(RESULTS / name, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)

def main():
    RESULTS.mkdir(exist_ok=True)
    periods = {k: defaultdict(set) for k in ("day", "month", "year")}
    blocks = {k: defaultdict(int) for k in periods}
    pool_ids, pool_blocks, first_month = defaultdict(set), defaultdict(int), {}
    for _, ts, pool, ids in load_payouts():
        t = datetime.fromtimestamp(ts, timezone.utc)
        for k, key in (("day", t.strftime("%Y-%m-%d")), ("month", t.strftime("%Y-%m")), ("year", str(t.year))):
            periods[k][key] |= ids
            blocks[k][key] += 1
        pool_ids[pool] |= ids
        pool_blocks[pool] += 1
        for a in ids:
            first_month.setdefault(a, t.strftime("%Y-%m"))
    new = defaultdict(int)
    for m in first_month.values():
        new[m] += 1
    for k in ("day", "year"):
        write(f"unique_per_{k}.csv", [k, "unique_addresses", "blocks"],
              [(p, len(s), blocks[k][p]) for p, s in sorted(periods[k].items())])
    write("unique_per_month.csv", ["month", "unique_addresses", "first_time_addresses", "blocks"],
          [(p, len(s), new[p], blocks["month"][p]) for p, s in sorted(periods["month"].items())])
    write("pools.csv", ["pool", "unique_addresses", "blocks"],
          sorted(((p, len(s), pool_blocks[p]) for p, s in pool_ids.items()), key=lambda r: -r[1]))
    print(f"{len(first_month):,} distinct payout addresses since genesis")

if __name__ == "__main__":
    main()
