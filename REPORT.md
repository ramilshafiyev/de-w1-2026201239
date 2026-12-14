# Həftə 1 Hesabatı — Fərdi Data Analizi (ID: 2026201239)

## 1. Dataset və Generator Emalı
* **Fayl:** `sales_2026201239.csv` — **811,641** data sətri (başlıqla birlikdə 811,642), ölçü **33.02 MB** (`du -h`: 34M).
* **Python generator (`src/task3_generator.py`):** Fayl `yield` və `csv.reader` ilə sətir-sətir emal edilib. Maksimum Python yaddaşı (`tracemalloc`): **71.69 KB (0.0700 MB)**, icra müddəti: **5.3786 san**, ümumi satış cəmi: **26,870,379.71** (24 `category × store` qrupu).

## 2. Format Müqayisəsi (3 ölçmənin ortası)

| Format | Ölçü (MB) | Yazma (s) | Tam oxu (s) | Yalnız `amount` (s) |
| :--- | ---: | ---: | ---: | ---: |
| CSV (clean) | 33.02 | 1.5272 | 0.0563 | 0.0987 |
| JSON Lines | 71.33 | 1.7342 | 3.1158 | 3.0601 |
| Parquet (snappy) | 6.28 | 0.2611 | 0.1974 | 0.0097 |
| **Parquet (zstd)** | **3.89** | **0.2656** | **0.0524** | **0.0108** |

**(a) Ən səmərəli format:** Mənim datamda ən səmərəli format **Parquet (zstd)** oldu. Ölçüsü cəmi **3.89 MB**-dır — bu, CSV-dən (33.02 MB) **8.5 dəfə**, JSON Lines-dan (71.33 MB) isə **18.3 dəfə** kiçikdir. Tam oxuma müddəti ən sürətlidir (**0.0524 s**), yalnız `amount` sütununun oxunması isə sütun-əsaslı (columnar) struktur sayəsində cəmi **0.0108 s** çəkir (JSONL-dən ~283 dəfə, CSV-dən ~9 dəfə sürətli). JSON Lines-ın CSV-dən 2.16 dəfə böyük olmasının səbəbi hər 811,641 sətirdə sütun adlarının (`"id"`, `"category"`, `"store"`, `"amount"`, `"sold_at"`) təkrarlanmasıdır; Parquet isə sütunları ayrı-ayrı saxlayır, təkrarlanan kateqoriya/mağaza dəyərlərini lüğət kodlaşdırması (dictionary encoding) və ZSTD ilə sıxışdırır.

## 3. Üç Aqreqasiya Üsulunun Müqayisəsi

| Üsul | Müddət (s) | Peak RAM (`tracemalloc`, MB) | Ümumi cəm |
| :--- | ---: | ---: | ---: |
| Python generator | 4.8752 | 0.0693 | 26,870,379.71 |
| Pandas (`chunksize=100_000`) | 2.7494 | 7.9607 | 26,870,379.71 |
| **DuckDB SQL** | **0.2103** | **0.0097** | **26,870,379.71** |

* **Eynilik yoxlaması:** Hər üç üsul eyni 24 qrupu və eyni ümumi cəmi (**26,870,379.71**) qaytardı. Qruplar üzrə maksimum mütləq fərq `0.0000000126` (Generator vs Pandas) və `0.0000000107` (Generator vs DuckDB) oldu — bu cüzi fərq IEEE 754 `float64` ədədlərinin toplama sırasından qaynaqlanır.
* **Sürət və yaddaş qeydi:** DuckDB vektorlaşdırılmış C++ mühərriki sayəsində generator-dan **23.2 dəfə**, Pandas chunk-dan **13.1 dəfə** sürətli işlədi. Qeyd: `tracemalloc` yalnız Python heap-ini ölçdüyü üçün DuckDB-nin C++ səviyyəsində istifadə etdiyi yaddaşı əks etdirmir.

## 4. Data Keyfiyyəti Sualları
* **(b) `store` sütununda vergül:** `head -5` nəticəsində 2-ci sətir `2,elektronika,"Bakı, Nərimanov",14.96,2026-03-13` kimidir. `csv.writer` tərkibində vergül olan dəyərləri RFC 4180 standartına uyğun olaraq qoşa dırnaq (`"..."`) içinə alır. Kodda adi `str.split(",")` əvəzinə `csv.reader`, `pd.read_csv` və DuckDB `read_csv` istifadə edildiyi üçün dırnaq daxilindəki vergül sütun ayırıcısı kimi qəbul olunmur və sütunlar sürüşmür.
* **(c) Ədədə çevrilməyən sətirlər:** Cəmi **2,380** sətir (datanın **0.293%**-i) birbaşa `float()`-a çevrilmədi; səbəb onluq nöqtənin vergüllə yazılmasıdır (nümunələr: `'9,91'`, `'13,34'`, `'5,79'`, `'32,01'`, `'13,13'`). Bu sətirləri silmək əvəzinə vergülü nöqtəyə çevirib (`replace(",", ".")`) hesablamaya daxil etdim. Həmin 2,380 sətrin ümumi məbləği **79,185.48** təşkil edir (ümumi cəmin **0.295%**-i); əgər silinsəydi ümumi dövriyyə 26,870,379.71 əvəzinə 26,791,194.23 çıxacaq və hesabat xətalı olacaqdı.

## 5. Sınanan Əlavə Alətlər
1. **`wc -l`, `du -h`, `head -5`:** Faylı Excel-də açmadan terminalda 1 saniyədən az vaxtda 811,642 sətri, 34M ölçünü və `"Bakı, Nərimanov"` dırnaq strukturunu gördüm.
2. **`pyarrow.parquet.ParquetFile.metadata`:** `sales_2026201239_zstd.parquet` faylının 1 row group-dan ibarət olduğunu və `amount` sütununun fayl oxunmadan belə `min=0.17`, `max=1900.51` statistikasının metadata-da saxlandığını yoxladım.
3. **`duckdb.sql("DESCRIBE ...")`:** DuckDB-nin `sold_at` sütununu avtomatik `DATE` tanıdığını, lakin 2,380 vergüllü dəyərə görə `amount` sütununu `VARCHAR` kimi təxmin etdiyini təsdiqlədim.