"""Merge block summaries and raw-coinbase reads into data/payouts.csv.gz (one row per block).

Payout set per block, in order of precedence:
  1. addresses read from the raw coinbase transaction (fetch_raw.py), if present
  2. the explorer's coinbase address list
  3. the P2PKH address of a bare-pubkey (P2PK) first output (2009-2012 era)
"""
import csv, gzip
from common import BLOCKS, PAYOUTS, RAW, p2pkh_address, read_jsonl

def first_output_pubkey(script_asm):
    t = script_asm.split()
    if len(t) == 3 and t[0] in ("OP_PUSHBYTES_65", "OP_PUSHBYTES_33") and t[2] == "OP_CHECKSIG":
        return t[1]
    return None

def payout_set(b, raw):
    if b["height"] in raw:
        return set(raw[b["height"]])
    if b["addrs"]:
        return set(b["addrs"])
    pk = first_output_pubkey(b["script"])
    return {p2pkh_address(pk)} if pk else set()

def main():
    raw = {r["height"]: r["ids"] for r in read_jsonl(RAW)}
    blocks = sorted(read_jsonl(BLOCKS), key=lambda b: b["height"])
    heights = [b["height"] for b in blocks]
    assert heights == list(range(len(heights))), "block heights have gaps - re-run fetch_blocks.py"
    with gzip.open(PAYOUTS, "wt", newline="", compresslevel=9) as f:
        w = csv.writer(f)
        w.writerow(["height", "timestamp", "pool", "addresses"])
        for b in blocks:
            w.writerow([b["height"], b["ts"], b["pool"], " ".join(sorted(payout_set(b, raw)))])
    print(f"wrote {len(blocks)} blocks to {PAYOUTS.name}")

if __name__ == "__main__":
    main()
