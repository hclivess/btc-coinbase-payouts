# btc-coinbase-payouts

How many distinct addresses have received Bitcoin block rewards — per day, month, year and mining pool, from the genesis block to today.

![Distinct payout addresses since genesis](results/payout_addresses_since_genesis.png)

## Results (blocks 0 – 979,208, to 7 Dec 2026)

- **274,999** distinct coinbase payout addresses since genesis.
- **160,812** of them were first paid in 2009–2011, during solo CPU/GPU mining.
- **99** addresses received block rewards in all of 2021, the lowest year on record.
- Pools that pay miners directly in the coinbase dominate the count:
  - Eligius: 35,674 addresses
  - BTCC: 22,350 addresses
  - OCEAN: 2,632 addresses
- The largest custodial pools reuse a handful of addresses:
  - Foundry USA: 9 over 77,337 blocks
  - AntPool: 79 over 112,826 blocks

| Year | Distinct payout addresses |
|---|---|
| 2009 | 32,490 |
| 2010 | 67,993 |
| 2011 | 60,329 |
| 2012 | 36,600 |
| 2013 | 23,729 |
| 2014 | 26,392 |
| 2015 | 10,164 |
| 2016 | 20,112 |
| 2017 | 6,752 |
| 2018 | 3,371 |
| 2019 | 497 |
| 2020 | 399 |
| 2021 | 99 |
| 2022 | 125 |
| 2023 | 167 |
| 2024 | 527 |
| 2025 | 1,331 |
| 2026 (to Dec 7) | 1,935 |

Full tables are in `results/`:
- `unique_per_day.csv`
- `unique_per_month.csv` (includes first-time addresses per month)
- `unique_per_year.csv`
- `pools.csv`

## Method

A block's payout set is every address its coinbase (block-reward) transaction pays.

- **Source:** the [mempool.space](https://mempool.space) API. Block summaries give the pool name and the coinbase address list.
- **Bare public keys (P2PK):** most 2009–2012 rewards were paid to a raw public key, with no address. Each key is counted as its P2PKH address, so the same key is counted once whether it was paid as a key or as an address.
- **Raw transactions where the summary is incomplete:** the explorer's address list leaves out P2PK outputs and is empty when the first output is non-standard. For these blocks the raw coinbase transaction is read instead (26,945 blocks):
  - every block with no usable summary, including about 140 Eligius-era blocks that each paid about 200 miners
  - every block below height 600,000 that pays 2 or more addresses
- **Periods:** days, months and years are UTC, by block timestamp. An address counts once per period.
- **Pools:** names are mempool.space's miner identification. "Unknown" means unidentified, which is almost all early solo mining.
- **Verification:** `verify.py` compares random blocks from each era, plus extra multi-output blocks, against their raw coinbase transactions. The published dataset passes with 0 mismatches.

## Reproduce

```bash
pip install -r requirements.txt
python aggregate.py && python chart.py      # from the included data/payouts.csv.gz
python verify.py                            # spot-check against the live explorer
```

`chart.py` uses the Inter font if installed and falls back to matplotlib's default otherwise.

From scratch (about 1.5–3 h, depending on how fast the API responds):

```bash
python fetch_blocks.py        # block summaries -> data/blocks.jsonl (resumable)
python fetch_raw.py           # raw coinbase reads -> data/raw_coinbase.jsonl (resumable)
python build_payouts.py       # -> data/payouts.csv.gz
python aggregate.py && python chart.py
```

| File | Role |
|---|---|
| `common.py` | paths, API access, P2PK→address, dataset loading |
| `fetch_blocks.py` | download block summaries for a height range |
| `fetch_raw.py` | read raw coinbase transactions where the summary is incomplete |
| `build_payouts.py` | merge into one payout set per block |
| `aggregate.py` | per-day/month/year/pool counts |
| `verify.py` | sample check against raw transactions |
| `chart.py` | render the chart |
