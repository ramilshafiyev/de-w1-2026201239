import csv
import time
import tracemalloc
from collections import defaultdict

import duckdb
import pandas as pd

CSV_PATH = "sales_2026201239.csv"
CHUNK_SIZE = 100_000


def agg_generator(filepath):
    totals = defaultdict(float)
    with open(filepath, "r", encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        next(reader)
        for row in reader:
            raw_amt = row[3]
            try:
                amt = float(raw_amt)
            except ValueError:
                amt = float(raw_amt.replace(",", "."))
            totals[(row[1], row[2])] += amt
    return dict(totals)


def agg_pandas_chunks(filepath, chunksize=CHUNK_SIZE):
    totals = defaultdict(float)
    for chunk in pd.read_csv(filepath, chunksize=chunksize, dtype={"amount": str}):
        chunk["amount"] = chunk["amount"].str.replace(",", ".", regex=False).astype("float64")
        grouped = chunk.groupby(["category", "store"])["amount"].sum()
        for (cat, store), val in grouped.items():
            totals[(cat, store)] += float(val)
    return dict(totals)


def agg_duckdb(filepath):
    con = duckdb.connect()
    query = f"""
        SELECT
            category,
            store,
            SUM(CAST(REPLACE(CAST(amount AS VARCHAR), ',', '.') AS DOUBLE)) AS total_amount
        FROM read_csv('{filepath}', header=true, types={{'amount': 'VARCHAR'}})
        GROUP BY category, store
    """
    rows = con.execute(query).fetchall()
    con.close()
    return {(cat, store): float(val) for cat, store, val in rows}


def measure(func):
    tracemalloc.start()
    t0 = time.perf_counter()
    result = func()
    elapsed = time.perf_counter() - t0
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return result, elapsed, peak_bytes / (1024 * 1024)


def main():
    gen_res, gen_t, gen_mem = measure(lambda: agg_generator(CSV_PATH))
    pd_res, pd_t, pd_mem = measure(lambda: agg_pandas_chunks(CSV_PATH))
    ddb_res, ddb_t, ddb_mem = measure(lambda: agg_duckdb(CSV_PATH))

    print("=== Üç üsulun müqayisəsi ===")
    print(f"| {'Üsul':<22} | {'Müddət (s)':>10} | {'Peak RAM (MB)':>13} | {'Ümumi cəm':>16} |")
    print(f"|{'-'*24}|{'-'*12}|{'-'*15}|{'-'*18}|")
    print(f"| {'Python generator':<22} | {gen_t:>10.4f} | {gen_mem:>13.4f} | {sum(gen_res.values()):>16,.2f} |")
    print(f"| {'Pandas (chunk=100k)':<22} | {pd_t:>10.4f} | {pd_mem:>13.4f} | {sum(pd_res.values()):>16,.2f} |")
    print(f"| {'DuckDB SQL':<22} | {ddb_t:>10.4f} | {ddb_mem:>13.4f} | {sum(ddb_res.values()):>16,.2f} |")

    # Nəticələrin eyniliyinin yoxlanması
    keys = sorted(gen_res.keys())
    same_keys = (set(gen_res.keys()) == set(pd_res.keys()) == set(ddb_res.keys()))
    max_diff_pd = max(abs(gen_res[k] - pd_res[k]) for k in keys)
    max_diff_ddb = max(abs(gen_res[k] - ddb_res[k]) for k in keys)

    print("\n=== Dəqiqlik yoxlaması ===")
    print(f"Qrup sayı eynidir ({len(keys)} qrup): {same_keys}")
    print(f"Max fərq (Generator vs Pandas): {max_diff_pd:.10f}")
    print(f"Max fərq (Generator vs DuckDB): {max_diff_ddb:.10f}")

    # Maraqlı məsləhət: DuckDB vs Pandas tip təxmini
    print("\n=== DuckDB DESCRIBE (avtomatik tip təxmini) ===")
    duckdb.sql(f"DESCRIBE SELECT * FROM '{CSV_PATH}'").show()


if __name__ == "__main__":
    main()