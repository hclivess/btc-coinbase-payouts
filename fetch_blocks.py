"""Download block summaries (pool, coinbase addresses, first coinbase output script) for a height range.

Resumable: heights already in data/blocks.jsonl are skipped.
Usage: python fetch_blocks.py [TOP] [BOTTOM] [THREADS]   (defaults: chain tip, 0, 8)
"""
import json, sys
from concurrent.futures import ThreadPoolExecutor
from common import BLOCKS, DATA, get, read_jsonl

def page(start):
    """One API call returns `start` and the 14 blocks below it."""
    return [{"height": b["height"], "ts": b["timestamp"], "pool": b["extras"]["pool"]["name"],
             "addrs": b["extras"].get("coinbaseAddresses") or [],
             "script": b["extras"].get("coinbaseSignature") or ""}
            for b in json.loads(get(f"/v1/blocks/{start}"))]

def main():
    top = int(sys.argv[1]) if len(sys.argv) > 1 else int(get("/blocks/tip/height"))
    bottom = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    threads = int(sys.argv[3]) if len(sys.argv) > 3 else 8
    DATA.mkdir(exist_ok=True)
    done = {b["height"] for b in read_jsonl(BLOCKS)}
    starts = [h for h in range(top, bottom - 1, -15)
              if any(x not in done for x in range(max(bottom, h - 14), h + 1))]
    print(f"{len(starts)} pages to fetch", flush=True)
    with open(BLOCKS, "a") as f, ThreadPoolExecutor(threads) as ex:
        for n, blocks in enumerate(ex.map(page, starts), 1):
            for b in blocks:
                if bottom <= b["height"] <= top and b["height"] not in done:
                    done.add(b["height"])
                    f.write(json.dumps(b) + "\n")
            if n % 1000 == 0:
                f.flush()
                print(f"{n}/{len(starts)} pages", flush=True)

if __name__ == "__main__":
    main()
