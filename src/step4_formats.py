import os
import sys
import time
import pandas as pd
import pyarrow.parquet as pq

sys.stdout.reconfigure(encoding="utf-8")

CSV_PATH = "sales_2026201118.csv"
JSONL_PATH = "sales_2026201118.jsonl"
PARQUET_SNAPPY = "sales_2026201118_snappy.parquet"
PARQUET_ZSTD = "sales_2026201118_zstd.parquet"
RUNS = 3


def avg_time(fn, runs=RUNS):
    times = []
    for _ in range(runs):
        t0 = time.perf_counter()
        fn()
        times.append(time.perf_counter() - t0)
    return sum(times) / len(times)


def file_mb(path):
    return os.path.getsize(path) / (1024 * 1024)


def load_clean_df():
    df = pd.read_csv(CSV_PATH, dtype={"amount": str})
    df["amount"] = df["amount"].str.replace(",", ".", regex=False).astype(float)
    return df


def main():
    print("CSV oxunur və təmizlənir...")
    df = load_clean_df()

    # 1. CSV (orijinal fayl — yazma vaxtı ölçülmür)
    csv_size = file_mb(CSV_PATH)
    csv_full = avg_time(lambda: pd.read_csv(CSV_PATH, dtype={"amount": str}))
    csv_amt = avg_time(lambda: pd.read_csv(CSV_PATH, usecols=["amount"], dtype={"amount": str}))

    # 2. JSON Lines
    jsonl_write = avg_time(lambda: df.to_json(JSONL_PATH, orient="records", lines=True, force_ascii=False))
    jsonl_size = file_mb(JSONL_PATH)
    jsonl_full = avg_time(lambda: pd.read_json(JSONL_PATH, lines=True))
    jsonl_amt = avg_time(lambda: pd.read_json(JSONL_PATH, lines=True)["amount"])

    # 3. Parquet (snappy)
    snappy_write = avg_time(lambda: df.to_parquet(PARQUET_SNAPPY, engine="pyarrow", compression="snappy", index=False))
    snappy_size = file_mb(PARQUET_SNAPPY)
    snappy_full = avg_time(lambda: pd.read_parquet(PARQUET_SNAPPY, engine="pyarrow"))
    snappy_amt = avg_time(lambda: pd.read_parquet(PARQUET_SNAPPY, engine="pyarrow", columns=["amount"]))

    # 4. Parquet (zstd)
    zstd_write = avg_time(lambda: df.to_parquet(PARQUET_ZSTD, engine="pyarrow", compression="zstd", index=False))
    zstd_size = file_mb(PARQUET_ZSTD)
    zstd_full = avg_time(lambda: pd.read_parquet(PARQUET_ZSTD, engine="pyarrow"))
    zstd_amt = avg_time(lambda: pd.read_parquet(PARQUET_ZSTD, engine="pyarrow", columns=["amount"]))

    print("\n=== Format Müqayisəsi (3 ölçmənin ortası) ===")
    print(f"{'Format':<18} | {'Ölçü (MB)':>10} | {'Yazma (s)':>10} | {'Tam oxu (s)':>12} | {'amount oxu (s)':>14}")
    print("-" * 76)
    print(f"{'CSV (orijinal)':<18} | {csv_size:>10.2f} | {'—':>10} | {csv_full:>12.4f} | {csv_amt:>14.4f}")
    print(f"{'JSON Lines':<18} | {jsonl_size:>10.2f} | {jsonl_write:>10.4f} | {jsonl_full:>12.4f} | {jsonl_amt:>14.4f}")
    print(f"{'Parquet (snappy)':<18} | {snappy_size:>10.2f} | {snappy_write:>10.4f} | {snappy_full:>12.4f} | {snappy_amt:>14.4f}")
    print(f"{'Parquet (zstd)':<18} | {zstd_size:>10.2f} | {zstd_write:>10.4f} | {zstd_full:>12.4f} | {zstd_amt:>14.4f}")

    # Maraqlı məsləhət: Parquet metadata yoxlanışı
    pf = pq.ParquetFile(PARQUET_ZSTD)
    meta = pf.metadata
    rg = meta.row_group(0)
    amt_col = rg.column(3)  # amount sütunu (index 3)
    print("\n=== Parquet (zstd) Metadata ===")
    print(f"Sətir sayı: {meta.num_rows:,} | Row group sayı: {meta.num_row_groups}")
    print(f"amount sütunu sıxışdırma: {amt_col.compression} | min: {amt_col.statistics.min} | max: {amt_col.statistics.max}")


if __name__ == "__main__":
    main()