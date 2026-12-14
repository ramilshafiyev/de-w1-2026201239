import csv
import os
import time
import tracemalloc
from collections import defaultdict

CSV_PATH = "sales_2026201239.csv"


def read_sales_rows(filepath):
    """Faylı RAM-a tam yükləmədən sətir-sətir oxuyan generator."""
    with open(filepath, "r", encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        next(reader)  # başlıq sətrini (header) ötürürük
        for row in reader:
            yield row


def process_with_generator(filepath):
    totals = defaultdict(float)
    row_count = 0
    bad_amount_count = 0
    bad_amount_sum = 0.0
    bad_samples = []

    for row in read_sales_rows(filepath):
        row_count += 1
        category = row[1]
        store = row[2]
        raw_amount = row[3]

        try:
            amount = float(raw_amount)
        except ValueError:
            # Səbəb: onluq ayırıcı nöqtə (.) əvəzinə vergül (,) ilə yazılıb
            bad_amount_count += 1
            if len(bad_samples) < 5:
                bad_samples.append(raw_amount)
            amount = float(raw_amount.replace(",", "."))
            bad_amount_sum += amount

        totals[(category, store)] += amount

    return totals, row_count, bad_amount_count, bad_amount_sum, bad_samples


def main():
    file_size_mb = os.path.getsize(CSV_PATH) / (1024 * 1024)

    tracemalloc.start()
    start_time = time.perf_counter()

    totals, row_count, bad_count, bad_sum, bad_samples = process_with_generator(CSV_PATH)

    elapsed = time.perf_counter() - start_time
    _, peak_mem = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    grand_total = sum(totals.values())
    impact_pct = (bad_sum / grand_total) * 100

    print(f"Fayl: {CSV_PATH} ({file_size_mb:.2f} MB)")
    print(f"Emal olunan sətir sayı: {row_count}")
    print(f"Ədədə birbaşa çevrilməyən sətir sayı: {bad_count} ({bad_count / row_count * 100:.3f}%)")
    print(f"Nümunə dəyərlər: {bad_samples}")
    print(f"Bu sətirlərin ümumi məbləği: {bad_sum:,.2f} (Ümumi cəmin {impact_pct:.3f}%-i)")
    print(f"İcra müddəti: {elapsed:.4f} san")
    print(f"Peak yaddaş (tracemalloc): {peak_mem / 1024:.2f} KB ({peak_mem / (1024 * 1024):.4f} MB)")
    print(f"Ümumi cəm (Grand Total): {grand_total:,.2f}")
    print("\n--- Kateqoriya × Mağaza üzrə cəmlər ---")
    for (cat, store), total in sorted(totals.items()):
        print(f"{cat:<14} | {store:<16} | {total:>14,.2f}")


if __name__ == "__main__":
    main()