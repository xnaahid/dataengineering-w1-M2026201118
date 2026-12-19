import csv
import sys
import time
import tracemalloc
from collections import defaultdict

sys.stdout.reconfigure(encoding="utf-8")

CSV_PATH = "sales_2026201118.csv"


def read_sales_rows(filepath: str):
    """Faylı yaddaşa bütöv yükləmədən sətir-sətir qaytaran generator."""
    with open(filepath, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            yield row


def aggregate_with_generator(filepath: str):
    totals = defaultdict(float)
    total_rows = 0
    bad_rows = 0
    unrecoverable_rows = 0
    fixed_amount_sum = 0.0
    sample_bad_values = []

    for row in read_sales_rows(filepath):
        total_rows += 1
        raw_amount = row["amount"].strip()
        try:
            amount = float(raw_amount)
        except ValueError:
            bad_rows += 1
            if len(sample_bad_values) < 5:
                sample_bad_values.append(raw_amount)
            try:
                amount = float(raw_amount.replace(",", "."))
                fixed_amount_sum += amount
            except ValueError:
                unrecoverable_rows += 1
                continue

        key = (row["category"], row["store"])
        totals[key] += amount

    return {
        "totals": totals,
        "total_rows": total_rows,
        "bad_rows": bad_rows,
        "unrecoverable_rows": unrecoverable_rows,
        "fixed_amount_sum": fixed_amount_sum,
        "sample_bad_values": sample_bad_values,
    }


def main():
    tracemalloc.start()
    t0 = time.perf_counter()

    res = aggregate_with_generator(CSV_PATH)

    elapsed = time.perf_counter() - t0
    current_mem, peak_mem = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    grand_total = sum(res["totals"].values())
    impact_pct = (res["fixed_amount_sum"] / grand_total * 100) if grand_total else 0.0

    print(f"Fayl: {CSV_PATH}")
    print(f"Ümumi sətir sayı: {res['total_rows']:,}")
    print(f"Ədədə birbaşa çevrilməyən (vergüllü) sətir sayı: {res['bad_rows']:,}")
    print(f"Bərpa olunmayan sətir sayı: {res['unrecoverable_rows']}")
    print(f"Nümunə problemli dəyərlər: {res['sample_bad_values']}")
    print(f"Bərpa olunan sətirlərin cəmi: {res['fixed_amount_sum']:,.2f} ({impact_pct:.4f}%)")
    print(f"Ümumi satış cəmi (hamısı): {grand_total:,.2f}")
    print(f"İcra müddəti: {elapsed:.4f} san")
    print(f"Maksimum yaddaş (tracemalloc peak): {peak_mem / (1024 * 1024):.4f} MB")
    print("\n--- Kateqoriya x Mağaza üzrə cəm ---")
    for (cat, store), val in sorted(res["totals"].items()):
        print(f"{cat:<14} | {store:<18} | {val:>14,.2f}")


if __name__ == "__main__":
    main()