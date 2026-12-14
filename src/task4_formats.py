import os
import statistics
import time
import pandas as pd
import pyarrow.parquet as pq

CSV_PATH = "sales_2026201239.csv"
CSV_CLEAN_PATH = "sales_2026201239_clean.csv"
JSONL_PATH = "sales_2026201239.jsonl"
PARQUET_SNAPPY_PATH = "sales_2026201239_snappy.parquet"
PARQUET_ZSTD_PATH = "sales_2026201239_zstd.parquet"
RUNS = 3


def avg_time(func, runs=RUNS):
    """Funksiyanı `runs` dəfə icra edib orta müddəti (saniyə) qaytarır."""
    times = []
    for _ in range(runs):
        t0 = time.perf_counter()
        func()
        times.append(time.perf_counter() - t0)
    return statistics.mean(times)


def file_size_mb(path):
    return os.path.getsize(path) / (1024 * 1024)


def load_clean_dataframe():
    df = pd.read_csv(CSV_PATH, dtype={"amount": str})
    df["amount"] = df["amount"].str.replace(",", ".", regex=False).astype("float64")
    return df


def main():
    print("Təmizlənmiş DataFrame yüklənir...")
    df = load_clean_dataframe()
    print(f"Sətir sayı: {len(df):,} | Sütunlar: {list(df.columns)}\n")

    results = []

    # 1. CSV (baza müqayisə üçün)
    t_write = avg_time(lambda: df.to_csv(CSV_CLEAN_PATH, index=False))
    t_read_full = avg_time(lambda: pd.read_csv(CSV_CLEAN_PATH))
    t_read_amt = avg_time(lambda: pd.read_csv(CSV_CLEAN_PATH, usecols=["amount"]))
    results.append(("CSV (clean)", file_size_mb(CSV_CLEAN_PATH), t_write, t_read_full, t_read_amt))

    # 2. JSON Lines
    t_write = avg_time(lambda: df.to_json(JSONL_PATH, orient="records", lines=True, force_ascii=False))
    t_read_full = avg_time(lambda: pd.read_json(JSONL_PATH, lines=True))
    t_read_amt = avg_time(lambda: pd.read_json(JSONL_PATH, lines=True)["amount"])
    results.append(("JSON Lines", file_size_mb(JSONL_PATH), t_write, t_read_full, t_read_amt))

    # 3. Parquet (snappy)
    t_write = avg_time(lambda: df.to_parquet(PARQUET_SNAPPY_PATH, engine="pyarrow", compression="snappy", index=False))
    t_read_full = avg_time(lambda: pd.read_parquet(PARQUET_SNAPPY_PATH, engine="pyarrow"))
    t_read_amt = avg_time(lambda: pd.read_parquet(PARQUET_SNAPPY_PATH, engine="pyarrow", columns=["amount"]))
    results.append(("Parquet (snappy)", file_size_mb(PARQUET_SNAPPY_PATH), t_write, t_read_full, t_read_amt))

    # 4. Parquet (zstd)
    t_write = avg_time(lambda: df.to_parquet(PARQUET_ZSTD_PATH, engine="pyarrow", compression="zstd", index=False))
    t_read_full = avg_time(lambda: pd.read_parquet(PARQUET_ZSTD_PATH, engine="pyarrow"))
    t_read_amt = avg_time(lambda: pd.read_parquet(PARQUET_ZSTD_PATH, engine="pyarrow", columns=["amount"]))
    results.append(("Parquet (zstd)", file_size_mb(PARQUET_ZSTD_PATH), t_write, t_read_full, t_read_amt))

    print(f"=== Format müqayisəsi ({RUNS} ölçmənin ortası) ===")
    print(f"| {'Format':<17} | {'Ölçü (MB)':>10} | {'Yazma (s)':>10} | {'Tam oxu (s)':>11} | {'Yalnız amount (s)':>17} |")
    print(f"|{'-'*19}|{'-'*12}|{'-'*12}|{'-'*13}|{'-'*19}|")
    for name, size, tw, tr, ta in results:
        print(f"| {name:<17} | {size:>10.2f} | {tw:>10.4f} | {tr:>11.4f} | {ta:>17.4f} |")

    # Maraqlı məsləhət: Parquet metadata yoxlaması
    print("\n=== Parquet Metadata (zstd) ===")
    pf = pq.ParquetFile(PARQUET_ZSTD_PATH)
    meta = pf.metadata
    print(f"Row groups: {meta.num_row_groups} | Rows: {meta.num_rows:,} | Columns: {meta.num_columns}")
    rg = meta.row_group(0)
    for i in range(rg.num_columns):
        col = rg.column(i)
        if col.path_in_schema == "amount":
            stats = col.statistics
            print(f"Sütun: {col.path_in_schema} | Compression: {col.compression} | Min: {stats.min} | Max: {stats.max}")


if __name__ == "__main__":
    main()