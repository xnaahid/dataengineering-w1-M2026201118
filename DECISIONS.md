# Qərar Jurnalı (DECISIONS.md)

**Tələbə:** Nahid Xaliqverdizade (`M2026201118`)

## Qərar 1: Vergüllü `amount` sətirlərini silmək əvəzinə bərpa etmək
- **Seçilən:** `float()` xətası verən sətirlərdə vergülü nöqtəyə çevirərək (`.replace(",", ".")`) ədədə çevirmək.
- **Rədd edilən alternativ:** Problemli sətirləri `dropna()` / `continue` ilə atmaq.
- **Səbəb (dataya istinadla):** Mənim datamda belə **3,251** sətir var və onların ümumi məbləği **107,013.44**-dür (ümumi `34,905,820.19` dövriyyənin **0.3066%**-i). Nümunə dəyərlərin (`'52,01'`, `'93,71'`) hamısı etibarlı satış rəqəmləri olduğu və `0` bərpa olunmayan sətir çıxdığı üçün onları silmək maliyyə nəticəsini təhrif edərdi.

## Qərar 2: Əsas saxlama formatı kimi Parquet (zstd) seçmək
- **Seçilən:** `Parquet (zstd)` (`4.97 MB`).
- **Rədd edilən alternativlər:** `Parquet (snappy)` (`8.08 MB`), `CSV` (`43.78 MB`) və `JSON Lines` (`93.50 MB`).
- **Səbəb (dataya istinadla):** `zstd` yazma vaxtında `snappy`-dən cəmi `0.0246 s` (`0.2888 s` vs `0.2642 s`) yavaş olsa da, faylı **38.5% daha kiçik** edir (`4.97 MB` vs `8.08 MB`) və tam oxumada hətta daha sürətlidir (`0.0408 s` vs `0.0521 s`). Yalnız `amount` oxuma fərqi isə cüzi (`0.0095 s` vs `0.0081 s`) olduğu üçün yaddaş və tam oxuma üstünlüyünə görə `zstd` seçildi.

## Qərar 3: Böyük CSV aqreqasiyası üçün DuckDB seçmək
- **Seçilən:** `DuckDB SQL` (`read_csv` + `GROUP BY`).
- **Rədd edilən alternativlər:** Saf Python generator (`14.6516 s`) və `pandas chunksize=100_000` (`3.5670 s`).
- **Səbəb (dataya istinadla):** Eyni `1,053,442` sətir üzərində DuckDB cəmi **0.2674 s** ərzində eyni 24 qrupu və eyni cəmi (`34,905,820.19`) hesabladı — generator-dan **54.8×**, pandas chunksize-dan **13.3×** sürətli. Generator yalnız çox məhdud RAM olan və xarici kitabxana quraşdırıla bilməyən mühitlər üçün uyğundur.
