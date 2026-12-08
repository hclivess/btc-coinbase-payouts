"""Shared helpers: paths, explorer API access, address derivation, dataset loading."""
import csv, gzip, hashlib, json, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA, RESULTS = ROOT / "data", ROOT / "results"
BLOCKS = DATA / "blocks.jsonl"          # explorer block summaries (fetch_blocks.py)
RAW = DATA / "raw_coinbase.jsonl"       # payout sets read from raw coinbase txs (fetch_raw.py)
PAYOUTS = DATA / "payouts.csv.gz"       # final per-block payout sets (build_payouts.py)
API = "https://mempool.space/api"

def get(path, retries=10):
    for i in range(retries):
        try:
            return urllib.request.urlopen(API + path, timeout=40).read()
        except Exception:
            time.sleep(3 + 4 * i)
    raise RuntimeError(f"failed: {path}")

_B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"

def p2pkh_address(pubkey_hex):
    """Legacy address of a public key, so bare-pubkey (P2PK) payouts compare with address payouts."""
    h160 = hashlib.new("ripemd160", hashlib.sha256(bytes.fromhex(pubkey_hex)).digest()).digest()
    data = b"\0" + h160
    data += hashlib.sha256(hashlib.sha256(data).digest()).digest()[:4]
    n, s = int.from_bytes(data, "big"), ""
    while n:
        n, r = divmod(n, 58)
        s = _B58[r] + s
    return "1" * (len(data) - len(data.lstrip(b"\0"))) + s

def coinbase_payouts(height):
    """Every address paid by a block's coinbase transaction, read from the raw transaction."""
    tx = json.loads(get(f"/block/{get(f'/block-height/{height}').decode()}/txs/0"))[0]
    assert tx["vin"][0]["is_coinbase"]
    ids = set()
    for v in tx["vout"]:
        if "scriptpubkey_address" in v:
            ids.add(v["scriptpubkey_address"])
        elif v["scriptpubkey_type"] == "p2pk":
            ids.add(p2pkh_address(v["scriptpubkey_asm"].split()[1]))
    return sorted(ids)

def read_jsonl(path):
    if not path.exists():
        return []
    with open(path) as f:
        return [json.loads(l) for l in f if l.strip().endswith("}")]

def load_payouts():
    """Yield (height, timestamp, pool, set_of_addresses) in height order."""
    with gzip.open(PAYOUTS, "rt", newline="") as f:
        for r in csv.DictReader(f):
            yield int(r["height"]), int(r["timestamp"]), r["pool"], set(r["addresses"].split())
