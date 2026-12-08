"""Read the raw coinbase transaction for blocks whose explorer summary is incomplete.

The summary's address list leaves out bare-pubkey (P2PK) outputs and is empty when the
first output is non-standard. So the raw transaction is read for:
  - blocks with no address and no bare-pubkey first output (e.g. ~140 Eligius-era blocks
    paying ~200 miners each behind a non-standard first output), and
  - blocks paying 2+ addresses below RAW_BELOW, where P2PK outputs still appear mid-list.
Above RAW_BELOW, multi-output coinbases matched the raw transaction in every sampled block (see verify.py).
Resumable. Usage: python fetch_raw.py [THREADS]
"""
import json, sys
from concurrent.futures import ThreadPoolExecutor
from common import BLOCKS, RAW, coinbase_payouts, read_jsonl
from build_payouts import first_output_pubkey

RAW_BELOW = 600_000

def needs_raw(b):
    if b["addrs"]:
        return len(b["addrs"]) >= 2 and b["height"] < RAW_BELOW
    return first_output_pubkey(b["script"]) is None

def main():
    threads = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    done = {r["height"] for r in read_jsonl(RAW)}
    todo = [b["height"] for b in read_jsonl(BLOCKS) if needs_raw(b) and b["height"] not in done]
    print(f"{len(todo)} blocks to read", flush=True)
    with open(RAW, "a") as f, ThreadPoolExecutor(threads) as ex:
        for n, (h, ids) in enumerate(ex.map(lambda h: (h, coinbase_payouts(h)), todo), 1):
            f.write(json.dumps({"height": h, "ids": ids}) + "\n")
            if n % 1000 == 0:
                f.flush()
                print(f"{n}/{len(todo)}", flush=True)

if __name__ == "__main__":
    main()
