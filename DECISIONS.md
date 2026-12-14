# Qərar Jurnalı (DECISIONS) — ID: 2026201239

## Qərar 1: Ədədə çevrilməyən `amount` sətirlərinin emalı
* **Seçilən yanaşma:** `ValueError` verən sətirlərdə onluq vergülü nöqtəyə çevirib (`replace(",", ".")`) `float64` tipinə salmaq.
* **Rədd edilən alternativ:** Xətalı sətirləri atmaq (`skip` / `errors="coerce"` ilə `NaN` edib silmək).
* **Səbəb (datama istinadla):** `sales_2026201239.csv` faylında belə **2,380** sətir (0.293%) var və hamısı lokal onluq ayırıcı fərqindən yaranan real satışlardır (`'9,91'`, `'13,34'` və s.). Onları atmaq **79,185.48** məbləğində (ümumi cəmin **0.295%**-i) real gəlir itkisinə səbəb olardı.

## Qərar 2: Analitik saxlama formatının seçilməsi
* **Seçilən yanaşma:** **Parquet (`zstd` sıxışdırma)**.
* **Rədd edilən alternativlər:** Parquet (`snappy`), JSON Lines və CSV.
* **Səbəb (datama istinadla):** Öz kompüterimdəki 3 ölçmənin ortasına görə Parquet (`zstd`) **3.89 MB** ölçü ilə `snappy`-dən (6.28 MB) **38% daha kiçik**, CSV-dən (33.02 MB) **8.5 dəfə**, JSON Lines-dan (71.33 MB) **18.3 dəfə** az yer tutur. Yazma müddəti `snappy` ilə demək olar eynidir (`0.2656 s` vs `0.2611 s`), tam oxuma isə daha sürətlidir (`0.0524 s` vs `0.1974 s`), yalnız `amount` oxunması isə cəmi `0.0108 s`-dir.

## Qərar 3: Aqreqasiya mühərriki və Pandas `chunksize` seçimi
* **Seçilən yanaşma:** Əsas analitik emal üçün **DuckDB SQL**; Pandas axın emalı üçün **`chunksize=100_000`** və `dtype={"amount": str}`.
* **Rədd edilən alternativlər:** Faylı tam RAM-a yükləmək (`pd.read_csv()` chunk-sız), çox kiçik `chunksize` (məs. `10_000`) və ya yalnız saf Python generator.
* **Səbəb (datama istinadla):** DuckDB 811,641 sətri **0.2103 s**-də emal edərək Python generator-dan (**4.8752 s**) 23 dəfə, Pandas chunk-dan (**2.7494 s**) 13 dəfə sürətli oldu. Pandas-da `chunksize=100_000` seçimi 811,641 sətri 9 hissədə emal edib peak RAM-ı **7.96 MB** səviyyəsində saxladı, `dtype={"amount": str}` isə qarışıq tip xəbərdarlığının (`DtypeWarning`) qarşısını aldı.