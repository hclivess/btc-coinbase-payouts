"""Check payout sets against raw coinbase transactions for a random sample of blocks in every era.

Usage: python verify.py [PER_ERA]   (default 10)
"""
import random, sys
from common import coinbase_payouts, load_payouts

ERAS = [(0, 100_000), (100_000, 200_000), (200_000, 300_000), (300_000, 500_000),
        (500_000, 700_000), (700_000, 10**9)]

def main():
    per_era = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    rows = {h: ids for h, _, _, ids in load_payouts()}
    multi = [h for h, ids in rows.items() if len(ids) >= 2]
    rng = random.Random()
    sample = [h for lo, hi in ERAS for h in rng.sample([x for x in rows if lo <= x < hi], per_era)]
    sample += rng.sample(multi, per_era)  # extra weight on multi-output coinbases
    bad = 0
    for h in sample:
        real = set(coinbase_payouts(h))
        if real != rows[h]:
            bad += 1
            print(f"MISMATCH at {h}: raw {len(real)} vs dataset {len(rows[h])}")
    print(f"checked {len(sample)} blocks, {bad} mismatches")
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()
