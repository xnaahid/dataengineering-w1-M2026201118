import csv
import sys
import time
import tracemalloc
from collections import defaultdict
import duckdb
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")

CSV_PATH = "sales_2026201118.csv"


def run_generator(filepath: str) -> dict:
    totals = defaultdict(float)
    with open(filepath, "r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            raw = row["amount"].strip()
            try:
                amt = float(raw)
            except ValueError:
                amt = float(raw.replace(",", "."))
            totals[(row["category"], row["store"])] += amt
    return dict(totals)


def run_pandas_chunks(filepath: str, chunksize: int = 100_000) -> dict:
    totals = defaultdict(float)
    reader = pd.read_csv(
        filepath,
        usecols=["category", "store", "amount"],
        dtype={"category": str, "store": str, "amount": str},
        chunksize=chunksize,
    )
    for chunk in reader:
        chunk["amount"] = chunk["amount"].str.replace(",", ".", regex=False).astype(float)
        grouped = chunk.groupby(["category", "store"])["amount"].sum()
        for key, val in grouped.items():
            totals[key] += float(val)
    return dict(totals)


def run_duckdb(filepath: str) -> dict:
    query = f"""
        SELECT
            category,
            store,
            SUM(CAST(REPLACE(amount, ',', '.') AS DOUBLE)) AS total_amount
        FROM read_csv('{filepath}', header=true, types={{'amount': 'VARCHAR'}})
        GROUP BY category, store
    """
    rows = duckdb.sql(query).fetchall()
    return {(cat, store): float(total) for cat, store, total in rows}


def benchmark(name, fn):
    tracemalloc.start()
    t0 = time.perf_counter()
    result = fn(CSV_PATH)
    elapsed = time.perf_counter() - t0
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return {
        "name": name,
        "result": result,
        "elapsed": elapsed,
        "peak_mb": peak / (1024 * 1024),
    }


def main():
    r_gen = benchmark("Python generator", run_generator)
    r_pd = benchmark("Pandas chunksize (100k)", run_pandas_chunks)
    r_ddb = benchmark("DuckDB SQL", run_duckdb)

    results = [r_gen, r_pd, r_ddb]

    print("=== Üç üsulun müqayisəsi ===")
    print(f"{'Üsul':<26} | {'Müddət (s)':>11} | {'Pik yaddaş (MB)*':>17} | {'Ümumi cəm':>15}")
    print("-" * 78)
    for r in results:
        total_sum = sum(r["result"].values())
        print(f"{r['name']:<26} | {r['elapsed']:>11.4f} | {r['peak_mb']:>17.4f} | {total_sum:>15,.2f}")
    print("*Qeyd: tracemalloc yalnız Python heap yaddaşını ölçür (C/C++ daxili buferləri istisna olmaqla).")

    # Nəticələrin eyniliyinin yoxlanılması
    keys = sorted(r_gen["result"].keys())
    max_diff_pd = max(abs(r_gen["result"][k] - r_pd["result"][k]) for k in keys)
    max_diff_ddb = max(abs(r_gen["result"][k] - r_ddb["result"][k]) for k in keys)
    print("\n=== Nəticə uyğunluğu ===")
    print(f"Qrup sayı: {len(keys)} (Generator={len(r_gen['result'])}, Pandas={len(r_pd['result'])}, DuckDB={len(r_ddb['result'])})")
    print(f"Maks. fərq (Generator vs Pandas): {max_diff_pd:.10f}")
    print(f"Maks. fərq (Generator vs DuckDB): {max_diff_ddb:.10f}")
    print("2 onluq dəqiqliklə eynidirmi?:",
          all(round(r_gen["result"][k], 2) == round(r_pd["result"][k], 2) == round(r_ddb["result"][k], 2) for k in keys))

    # Maraqlı məsləhət 2: DuckDB vs Pandas tip təxmini
    print("\n=== Tip təxmini: DuckDB DESCRIBE ===")
    print(duckdb.sql(f"DESCRIBE SELECT * FROM '{CSV_PATH}'"))
    print("=== Tip təxmini: Pandas read_csv (default) ===")
    sample_df = pd.read_csv(CSV_PATH, nrows=10_000)
    print(sample_df.dtypes)


if __name__ == "__main__":
    main()