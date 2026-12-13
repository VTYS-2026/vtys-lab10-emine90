#!/usr/bin/env python3
"""Kişiye özel veri üreteci — Föy 10 (FıratFit zinciri: büyük veri)

Kullanım:
    python3 veri/uret.py <ogrenci_no>

İki çıktı üretir:
  * veri/subeler.csv   — 80 şube (kişiye özel şehir dağılımı)
  * veri/kurulum.sql   — DuckDB kurulum betiği: 4–5 MİLYON satırlık
    ziyaretler tablosunu size özel parametrelerle, salt aritmetikle üretir

Neden indirme yok? Milyonlarca satırı dosyayla dağıtmak yerine, veriyi
deterministik bir formülle yerinde üretiyoruz: aynı numara, her makinede ve
her DuckDB sürümünde AYNI veriyi verir (formülde random yok, hash yok —
yalnızca modüler aritmetik var).
"""
import csv
import random
import sys
from pathlib import Path

SEHIRLER = ["Elazığ", "Malatya", "Diyarbakır", "Ankara", "İstanbul",
            "İzmir", "Gaziantep", "Erzurum"]

SUBE_SAYISI = 80
M = 104729          # asal modül
GUN_SAYISI = 1096   # 2023-01-01'den ~3 yıl


def parametreler(ogrno: str):
    tohum = int(ogrno)
    return {
        "seed": tohum % 1000003,
        "n": 4_000_000 + tohum % 1_000_000,
    }


def subeler_uret(ogrno: str):
    rnd = random.Random(int(ogrno))
    return [{"sube_id": i, "sehir": rnd.choice(SEHIRLER),
             "acilis_yili": rnd.randint(2010, 2024)}
            for i in range(1, SUBE_SAYISI + 1)]


def satir(i, seed):
    """Tek ziyaret satırı — kurulum.sql'deki formülün birebir Python'u.
    (Değerlendirici beklenen sonuçları bu fonksiyonla hesaplar.)"""
    x = ((i * 48271 + seed) % M) % 80
    y = ((i * 69997 + seed) % M) % 80
    return {
        "sube_id": 1 + min(x, y),                       # popülerlik eğimi
        "uye_id": 1 + (i * 69621 + seed) % 14983,
        "gun": (i * 16807 + seed) % GUN_SAYISI,          # 2023-01-01 + gun
        "sure_dk": 10 + (i * 8121 + seed) % 170,
        # 31397 asaldir ve 50 ile aralarinda asaldir; eski carpan 31415
        # 50'ye bolununce 15 kaliyordu, bu yuzden gelir sutunu 50 degil
        # yalnizca 10 farkli deger aliyordu (5, 30, 55, ... 230).
        "gelir": 5 * ((i * 31397 + seed) % 50),
    }


KURULUM_SABLONU = """-- =====================================================
-- Föy 10 — DuckDB kurulum betiği (uret.py tarafından üretildi)
-- Çalıştırma (repo kökünden):
--   duckdb veri/firatfit.duckdb
--   .read veri/kurulum.sql
-- Üretim + dışa aktarma toplam ~15-30 sn sürer.
-- =====================================================
CREATE OR REPLACE TABLE subeler AS
SELECT * FROM read_csv_auto('veri/subeler.csv', header=true);

CREATE OR REPLACE TABLE ziyaretler AS
SELECT i AS giris_id,
       1 + LEAST(((i*48271 + {seed}) % 104729) % 80,
                 ((i*69997 + {seed}) % 104729) % 80)          AS sube_id,
       1 + (i*69621 + {seed}) % 14983                          AS uye_id,
       DATE '2023-01-01' + CAST((i*16807 + {seed}) % 1096 AS INTEGER) AS tarih,
       CAST(10 + (i*8121 + {seed}) % 170 AS SMALLINT)          AS sure_dk,
       5 * ((i*31397 + {seed}) % 50)                           AS gelir
FROM range(1, {n} + 1) t(i);

-- Format karşılaştırması için aynı veriyi iki biçimde dışa aktar
-- (bu dosyalar .gitignore'dadır: BÜYÜK VERİ GIT'E KONMAZ!)
COPY ziyaretler TO 'veri/ziyaretler.parquet' (FORMAT PARQUET);
COPY ziyaretler TO 'veri/ziyaretler.csv' (FORMAT CSV, HEADER);

SELECT COUNT(*) AS satir_sayisi FROM ziyaretler;
"""


def main():
    if len(sys.argv) != 2 or not sys.argv[1].isdigit():
        print("Kullanım: python3 veri/uret.py <ogrenci_no>")
        sys.exit(1)

    ogrno = sys.argv[1]
    klasor = Path(__file__).resolve().parent
    p = parametreler(ogrno)

    with open(klasor / "subeler.csv", "w", newline="", encoding="utf-8") as f:
        yazici = csv.DictWriter(f, fieldnames=["sube_id", "sehir", "acilis_yili"])
        yazici.writeheader()
        yazici.writerows(subeler_uret(ogrno))
    (klasor / "kurulum.sql").write_text(KURULUM_SABLONU.format(**p),
                                        encoding="utf-8")
    print(f"Üretildi: subeler.csv (80 şube) ve kurulum.sql")
    print(f"  Ziyaret satırı: {p['n']:,} (size özel)")
    print("Şimdi: duckdb veri/firatfit.duckdb  →  .read veri/kurulum.sql")


if __name__ == "__main__":
    main()
