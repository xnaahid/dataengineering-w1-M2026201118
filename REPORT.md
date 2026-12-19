# Həftə 1 Hesabatı: Mühit, Formatlar və Böyük Fayllar

**Tələbə:** Nahid Xaliqverdizade · **Tələbə ID:** M2026201118 · **Qrup:** M656a  
**Dataset:** `sales_2026201118.csv` — **1,053,442** sətir (header ilə 1,053,443), **43.78 MB** (6 kateqoriya × 4 mağaza = 24 qrup).

---

## (a) Hansı format ən səmərəlidir?

| Format | Ölçü (MB) | Yazma (s) | Tam oxuma (s) | Yalnız `amount` oxuma (s) |
| :--- | ---: | ---: | ---: | ---: |
| CSV (orijinal) | 43.78 | — | 0.1630 | 0.1853 |
| JSON Lines | 93.50 | 1.8184 | 2.8176 | 2.7459 |
| Parquet (snappy) | 8.08 | 0.2642 | 0.0521 | 0.0081 |
| Parquet (zstd) | **4.97** | 0.2888 | **0.0408** | 0.0095 |

*Hər müddət lokal kompüterdə 3 ölçmənin ortasıdır.*

Mənim datamda ən səmərəli format **Parquet (zstd)**-dir: CSV-dən **8.8 dəfə** (`43.78 MB` → `4.97 MB`), JSON Lines-dan isə **18.8 dəfə** (`93.50 MB` → `4.97 MB`) kiçikdir və tam oxumada ən sürətlidir (`0.0408 s`). Yalnız `amount` sütununu oxuyanda **Parquet (snappy)** (`0.0081 s`) və **Parquet (zstd)** (`0.0095 s`) demək olar bərabərdir və JSONL-dən (~`2.75 s`) **~290–340 dəfə** sürətlidir.  
**Səbəb:** JSON Lines hər sətirdə bütün sütun adlarını (`"category":`, `"store":` və s.) mətn kimi təkrarladığı üçün CSV-dən 2.1 dəfə böyüyür. Parquet isə sütun-əsaslı (columnar) binar formatdır: təkrarlanan kateqoriya/mağaza dəyərlərini lüğət (dictionary encoding) və ZSTD/Snappy ilə sıxışdırır, tək sütun oxuyanda isə digər 4 sütunu diskdən ümumiyyətlə oxumur.

---

## (b) `store` sütunundakı vergüllü dəyər CSV-də necə saxlanılıb?

`Bakı, Nərimanov` dəyəri daxilində vergül olduğu üçün `csv.writer` (RFC 4180 standartı) onu avtomatik olaraq qoşa dırnaq içində yazır: `"Bakı, Nərimanov"`. Sütunların sürüşməməsinin səbəbi faylı sadə `line.split(",")` ilə deyil, CSV qaydalarını tanıyan parserlərlə (`csv.DictReader`, `pandas.read_csv`, DuckDB `read_csv`) oxumağımdır — bu parserlər dırnaq daxilindəki vergülü sütun ayırıcısı yox, mətnin hissəsi kimi qəbul edir.

---

## (c) Ədədə çevrilməyən sətirlər və nəticəyə təsiri

`1,053,442` sətirdən **3,251** sətirdə (`0.3086%`) `amount` dəyəri onluq nöqtə əvəzinə vergüllə yazılıb (nümunə: `'52,01'`, `'93,71'`, `'19,12'`, `'13,58'`, `'92,62'`). Bu sətirləri silmək əvəzinə vergülü nöqtəyə çevirərək (`.replace(",", ".")`) bərpa etdim; bərpa olunmayan sətir sayı **0** oldu. Bərpa olunan sətirlərin cəmi **107,013.44**-dür ki, bu da ümumi satışın (`34,905,820.19`) **0.3066%**-ni təşkil edir. Onları silsəydim, hesabatda `107,013.44` məbləğində süni itki yaranacaqdı.

---

## Üç aqreqasiya üsulunun müqayisəsi

| Üsul | Müddət (s) | Pik yaddaş (MB)* | Ümumi cəm |
| :--- | ---: | ---: | ---: |
| Python generator (`csv.DictReader`) | 14.6516 | 0.0749 | 34,905,820.19 |
| Pandas `chunksize=100_000` | 3.5670 | 7.1934 | 34,905,820.19 |
| DuckDB SQL | **0.2674** | 0.0091 | 34,905,820.19 |

*\*`tracemalloc` yalnız Python heap yaddaşını ölçür (DuckDB və Pandas-ın C/C++ daxili buferləri istisna olmaqla).*  
Bütün 24 qrup üzrə nəticələr 2 onluq dəqiqliklə **100% eynidir** (maksimum fərq `2.37e-8` olub, yalnız IEEE 754 `float64` toplama ardıcıllığından qaynaqlanır). DuckDB vektorlaşdırılmış C++ mühərriki və paralelləşdirmə sayəsində generator-dan **54.8 dəfə**, `pandas chunksize`-dan **13.3 dəfə** sürətli işlədi.

---

## Maraqlı məsləhətlərdən öyrəndiklərim

1. **Parquet metadata (`ParquetFile.metadata`):** `sales_2026201118_zstd.parquet` faylının `2` row group-dan ibarət olduğunu və faylı oxumadan `amount` sütununun `min=0.14`, `max=2032.51` statistikasını dərhal görməyin mümkün olduğunu öyrəndim.
2. **DuckDB vs Pandas tip təxmini (`DESCRIBE SELECT`):** DuckDB `sold_at` sütununu avtomatik `DATE` kimi tanıdığı halda, Pandas default olaraq onu `str` kimi oxudu; hər iki alət isə vergüllü sətirlərə görə `amount` sütununu mətn (`VARCHAR`/`str`) kimi təyin etdi.
