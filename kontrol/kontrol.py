#!/usr/bin/env python3
"""Föy 10 — Otomatik Değerlendirici

GitHub Actions içinde çalışır. Öğrencinin numarasından üretilen KİŞİYE ÖZEL
4–5 milyon satırlık ziyaret verisini CI'daki DuckDB'de yeniden kurar,
analitik sorguları çalıştırır ve Python'la aynı formülden hesaplanan
beklenen değerlerle karşılaştırır. Formülde random yoktur; sonuçlar her
ortamda birebir aynıdır.
"""
import os
import re
import sys
from collections import Counter
from decimal import Decimal
from datetime import date, timedelta
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK / "veri"))
from uret import parametreler, subeler_uret, KURULUM_SABLONU  # noqa: E402

try:
    import duckdb
except ImportError:
    print("HATA: duckdb kurulu değil (pip install duckdb).")
    sys.exit(2)

SONUCLAR = []


def kaydet(gorev, alinan, tam, mesaj):
    SONUCLAR.append((gorev, alinan, tam, mesaj))
    durum = "✓" if alinan == tam else ("~" if alinan > 0 else "✗")
    print(f"[{durum}] {gorev}: {alinan}/{tam} — {mesaj}")


def oku(yol):
    p = KOK / yol
    # is_file(): ogrenci bazen dosya yerine AYNI ADLA KLASOR olusturuyor
    # (ornegin "sonuc/g1.txt/g1.txt"). exists() bunu dosya sanip read_bytes()
    # ile cokuyor ve TUM degerlendirme sifirlaniyordu.
    if not p.is_file():
        return None
    try:
        ham = p.read_bytes()
    except OSError:
        return None
    # Windows'ta PowerShell'in ">" yonlendirmesi UTF-16 yazar; Not Defteri de
    # UTF-8'e BOM ekler. Bunlari cozmezsek ogrencinin dogru cikti dosyasi
    # taninmaz ve haksiz puan kaybi olur.
    if ham[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return ham.decode("utf-16", errors="replace")
    return ham.decode("utf-8-sig", errors="replace")


def ogrno_al():
    icerik = oku("ogrno.txt")
    if icerik is None:
        return None
    icerik = icerik.strip()
    return icerik if icerik.isdigit() else None


def sayi_var(metin, deger):
    return re.search(rf"(?<!\d){deger}(?!\d)", metin) is not None


def sql_govdesi(q):
    """Yorumlari atip geriye kalan SQL'i dondurur.

    Sablonda her basligin altinda "-- (Sehir basina toplam gelir...)" gibi
    bir aciklama var. Bunu bos saymazsak, hic sorgu yazmamis ogrenciye
    "sorgu yok" yerine "NoneType object has no attribute fetchall" gibi
    anlamsiz bir ic hata mesaji gidiyordu.
    """
    g = re.sub(r"/\*.*?\*/", " ", q or "", flags=re.S)
    g = re.sub(r"--[^\n]*", " ", g)
    return g.strip().rstrip(";").strip()


def sorgulari_ayir(metin, on_ek):
    parcalar = re.split(rf"--\s*Soru\s*{on_ek}\.(\d)[^\n]*", metin or "")
    sorgular = {}
    for i in range(1, len(parcalar) - 1, 2):
        sorgular[int(parcalar[i])] = parcalar[i + 1].strip().rstrip(";")
    return sorgular


def _n(v):
    """Sayisal degerleri karsilastirilabilir metne cevirir."""
    if isinstance(v, bool):
        return str(v)
    if isinstance(v, (float, Decimal)):
        return str(int(v)) if v == int(v) else str(v)
    return str(v)


def _esle(rows, beklenen):
    """(etiket, olcut) ikilisini HANGI sutunlarda olursa olsun arar.

    Foyde sutun sirasi sart kosulmamisti; "SELECT sehir, SUM(gelir),
    COUNT(*)" ya da "SELECT SUM(gelir), sehir" yazan ogrenci dogru
    sonucu urettigi halde puan kaybediyordu. Bulunursa olcut sutununun
    indisini dondurur.
    """
    if not rows:
        return None
    for i in range(len(rows[0])):
        for j in range(len(rows[0])):
            if i != j and Counter({(_n(r[i]), _n(r[j])): 1 for r in rows}) == beklenen:
                return j
    return None


def _azalan(rows, j):
    d = [r[j] for r in rows]
    return d == sorted(d, reverse=True)


# ------------------------------------------------------------- beklenenler
def beklenenleri_hesapla(ogrno):
    """kurulum.sql'deki formülün birebir Python'u — 4-5M satır, ~5 sn."""
    p = parametreler(ogrno)
    seed, n = p["seed"], p["n"]
    sehir = {s["sube_id"]: s["sehir"] for s in subeler_uret(ogrno)}

    sube_ziyaret = Counter()
    sehir_gelir = Counter()
    sehir_sure = Counter()
    yil_ziyaret = Counter()
    bas = date(2023, 1, 1)
    gun_yili = [(bas + timedelta(days=g)).year for g in range(1096)]
    toplam_gelir = 0

    M = 104729
    for i in range(1, n + 1):
        x = ((i * 48271 + seed) % M) % 80
        y = ((i * 69997 + seed) % M) % 80
        sube = 1 + (x if x < y else y)
        gun = (i * 16807 + seed) % 1096
        sure = 10 + (i * 8121 + seed) % 170
        gelir = 5 * ((i * 31397 + seed) % 50)
        sube_ziyaret[sube] += 1
        s = sehir[sube]
        sehir_gelir[s] += gelir
        sehir_sure[s] += sure
        yil_ziyaret[gun_yili[gun]] += 1
        toplam_gelir += gelir

    sirali = sube_ziyaret.most_common()
    esik = sirali[4][1]
    return {
        "n": n,
        "toplam_gelir": toplam_gelir,
        "2.1": Counter({(s, str(v)): 1 for s, v in sehir_gelir.items()}),
        "2.2": sorted(yil_ziyaret.items()),
        "2.3": {"esikler": [v for _, v in sirali[:5]],
                "adaylar": {(str(sid), str(v)) for sid, v in sirali if v >= esik}},
        "2.4": Counter({(s, str(v)): 1 for s, v in sehir_sure.items()}),
    }


# ------------------------------------------------------------- kontroller
def kontrol_g1(b):
    icerik = (oku("sonuc/g1.txt") or "")
    puan = 0
    mesajlar = []
    if not icerik:
        kaydet("Görev 1 (Keşif)", 0, 15, "sonuc/g1.txt bulunamadı.")
        return
    if sayi_var(icerik, b["n"]):
        puan += 8
    else:
        mesajlar.append("Size özel satır sayısı transkriptte yok.")
    # Komutun kendisini aramak yetmez: ogrenci cikti yonlendirirse
    # (duckdb ... > sonuc/g1.txt) dosyada yalniz SONUC tablosu olur,
    # "SUMMARIZE" kelimesi hic gecmez. O yuzden ciktinin kendi imzasi
    # olan sutun basliklari da kabul edilir.
    if ("SUMMARIZE" in icerik.upper()
            or ("approx_unique" in icerik.lower()
                and "null_percentage" in icerik.lower())):
        puan += 4
    else:
        mesajlar.append("SUMMARIZE çıktısı eksik.")
    if len(icerik.strip()) >= 250:
        puan += 3
    else:
        mesajlar.append("Gözlem notu kısa.")
    kaydet("Görev 1 (Keşif)", puan, 15, " ".join(mesajlar) or "Keşif kanıtı tam.")


def kontrol_g2(con, b):
    sorgular = sorgulari_ayir(oku("sql/g2_analiz.sql"), 2)
    puan = 0
    mesajlar = []
    puanlar = {1: 7, 2: 6, 3: 6, 4: 6}
    for no in (1, 2, 3, 4):
        q = sorgular.get(no, "")
        if not sql_govdesi(q):
            mesajlar.append(f"2.{no}: sorgu yok.")
            continue
        try:
            sonuc = con.execute(q)
            if sonuc is None:
                mesajlar.append(f"2.{no}: çalıştırılabilir bir SQL ifadesi bulunamadı.")
                continue
            rows = sonuc.fetchall()
        except Exception as e:
            mesajlar.append(f"2.{no}: sorgu hatası ({str(e).splitlines()[0]}).")
            continue

        if no == 1:
            j = _esle(rows, b["2.1"])
            dogru = j is not None and _azalan(rows, j)
        elif no == 2:
            dogru = False
            for i in range(len(rows[0]) if rows else 0):
                for k in range(len(rows[0])):
                    if i == k:
                        continue
                    try:
                        if [(int(r[i]), int(r[k])) for r in rows] == b["2.2"]:
                            dogru = True
                    except (TypeError, ValueError):
                        pass
        elif no == 3:
            dogru = False
            for i in range(len(rows[0]) if len(rows) == 5 else 0):
                for k in range(len(rows[0])):
                    if i == k:
                        continue
                    try:
                        sayilar = [int(r[k]) for r in rows]
                    except (TypeError, ValueError):
                        continue
                    if (sayilar == b["2.3"]["esikler"]
                            and all((_n(r[i]), _n(r[k])) in b["2.3"]["adaylar"]
                                    for r in rows)):
                        dogru = True
        else:
            j = _esle(rows, b["2.4"])
            dogru = j is not None and _azalan(rows, j)
        if dogru:
            puan += puanlar[no]
            mesajlar.append(f"2.{no}: doğru.")
        else:
            mesajlar.append(f"2.{no}: sonuç beklenenden farklı.")
    # Foy sonuc/g2.txt'yi de istiyor ama puani SQL belirliyor; dosya yoksa
    # ogrenci en azindan uyarilsin (asistan transkripti okuyor).
    if not oku("sonuc/g2.txt"):
        mesajlar.append("(sonuc/g2.txt yok — puanı etkilemez, asistan için gerekli.)")
    kaydet("Görev 2 (Analiz)", puan, 25, " ".join(mesajlar))


def boyut_kanit_var(metin):
    """Iki dosyanin boyutu transkriptte var mi?

    "ls -lh" MB/GB basar, ama foyun Windows icin onerdigi "dir veri" ve
    PowerShell'in Get-ChildItem'i bayt basar (153.118.210 / 153118210).
    Yalnizca MB/GB arayan eski kontrol, Windows kullanan ogrenciye
    haksiz yere 5 puan kaybettiriyordu.
    """
    if re.search(r"\d+(?:[.,]\d+)?\s*[KMG]i?B?\b", metin):
        return True
    for satir in metin.splitlines():
        if not re.search(r"ziyaretler\.(csv|parquet)", satir, re.I):
            continue
        for s in re.findall(r"\d[\d.,]*", satir):
            try:
                if int(s.replace(".", "").replace(",", "")) >= 1_000_000:
                    return True
            except ValueError:
                pass
    return False


def kontrol_g3(b):
    icerik = oku("sonuc/g3.txt") or ""
    puan = 0
    mesajlar = []
    if not icerik:
        kaydet("Görev 3 (Format Savaşı)", 0, 25, "sonuc/g3.txt bulunamadı.")
        return
    if sayi_var(icerik, b["toplam_gelir"]):
        puan += 8
        mesajlar.append("Toplam gelir değeri sizin verinizle uyumlu.")
    else:
        mesajlar.append("Sorgunun sonucu (size özel toplam gelir) transkriptte yok.")
    # DuckDB CLI tek sorgu icin "Run Time (s): real ... user ... sys ..."
    # satirini basar. Eski sayac bu TEK satirda "Run Time" ve "real " diye
    # iki eslesme buluyordu; tek sorguyu zamanlayan ogrenci de puani
    # aliyordu. Artik zamanlama SATIRI sayiliyor: iki olcum, iki satir.
    zaman = len([s for s in icerik.splitlines()
                 if re.search(r"Run Time|real\s+[\d.]+", s)])
    if zaman >= 2:
        puan += 6
    else:
        mesajlar.append(".timer çıktıları (CSV ve Parquet için) eksik.")
    if "parquet" in icerik.lower() and "csv" in icerik.lower() \
            and boyut_kanit_var(icerik):
        puan += 5
    else:
        mesajlar.append("İki dosyanın boyut karşılaştırması eksik.")
    if len(icerik.strip()) >= 350:
        puan += 6
    else:
        mesajlar.append("Yorum kısa (kolonar depolama neden kazandı?).")
    kaydet("Görev 3 (Format Savaşı)", puan, 25, " ".join(mesajlar))


def kontrol_g4(b):
    icerik = oku("sonuc/g4.txt") or ""
    puan = 0
    mesajlar = []
    if not icerik:
        kaydet("Görev 4 (Postgres Yüzleşmesi)", 0, 20, "sonuc/g4.txt bulunamadı.")
        return
    en_yuksek = max(int(v) for (_, v), _ in b["2.1"].items())
    if sayi_var(icerik, en_yuksek):
        puan += 8
        mesajlar.append("Postgres tarafındaki sonuç sizin verinizle uyumlu.")
    else:
        mesajlar.append("2.1 sorgusunun en yüksek şehir toplamı transkriptte yok "
                        "(aynı sorguyu Postgres'te de çalıştırdınız mı?).")
    if re.search(r"Time:\s*[\d.,]+\s*ms", icerik):
        puan += 6
    else:
        mesajlar.append("psql \\timing çıktısı eksik.")
    if len(icerik.strip()) >= 300:
        puan += 6
    else:
        mesajlar.append("Karşılaştırma yorumu kısa (OLTP vs OLAP).")
    kaydet("Görev 4 (Postgres Yüzleşmesi)", puan, 20, " ".join(mesajlar))


def ogrenci_metni(markdown):
    """Markdown'dan kod bloklarini atip ogrencinin KENDI yazdigi metni birakir.

    Yapay zekanin urettigi SQL'i yapistirip tek satir elestiri yazmayan
    teslimler yalnizca uzunluga bakildiginda esigi gecip tam puan aliyordu
    (gercek teslimlerde tespit edildi). Puan artik duz metne gore verilir.
    """
    m = markdown or ""
    m = re.sub(r"```.*?```", " ", m, flags=re.S)
    m = re.sub(r"```.*", " ", m, flags=re.S)
    m = re.sub(r"^\s{4,}\S.*$", " ", m, flags=re.M)
    m = re.sub(r"`[^`]*`", " ", m)
    return re.sub(r"\s+", " ", m).strip()


def kontrol_ai():
    icerik = oku("sonuc/ai_elestiri.md")
    if not icerik or len(ogrenci_metni(icerik)) < 300:
        kaydet("AI Köşesi", 0, 10,
               "sonuc/ai_elestiri.md yok ya da eleştiri metniniz 300 karakterden kısa "
               "(yapıştırdığınız kod blokları sayılmaz). Föyde istenen iki "
               "somut eleştiriyi yazdığınızda bu uzunluk zaten aşılır "
               "(içerik ayrıca asistan tarafından okunur).")
    else:
        kaydet("AI Köşesi", 10, 10,
               "Dosya teslim edildi (isabet puanı asistan değerlendirmesiyle kesinleşir).")


# ------------------------------------------------------------- ana akış
def main():
    print("=" * 64)
    print("Föy 10 — Otomatik Değerlendirme")
    print("=" * 64)

    ogrno = ogrno_al()
    if not ogrno:
        print("HATA: ogrno.txt bulunamadı ya da geçerli bir numara içermiyor.")
        sys.exit(1)
    print(f"Öğrenci no: {ogrno}\n")

    print("Beklenen değerler hesaplanıyor (~5 sn)...")
    b = beklenenleri_hesapla(ogrno)

    print("Büyük tablo CI'daki DuckDB'de kuruluyor...")
    import csv as csv_mod
    p = parametreler(ogrno)
    subeler_yolu = KOK / "veri" / "subeler.csv"
    with open(subeler_yolu, "w", newline="", encoding="utf-8") as f:
        yazici = csv_mod.DictWriter(f, fieldnames=["sube_id", "sehir", "acilis_yili"])
        yazici.writeheader()
        yazici.writerows(subeler_uret(ogrno))
    kurulum = KURULUM_SABLONU.format(**p)
    # Dışa aktarma satırları CI'da da ÇALIŞTIRILIR. Güdümlü bölüm
    # "dosyaya doğrudan SQL"i öğrettiği için öğrenci Görev 2 sorgusunu
    # FROM 'veri/ziyaretler.parquet' diye yazabiliyor; dosyalar yoksa
    # kendi makinesinde doğru olan sorgu CI'da "No files found" ile
    # sıfırlanıyordu. İki dosyayı yazmak birkaç saniye sürer.
    con = duckdb.connect()
    os.chdir(KOK)          # read_csv_auto('veri/...') göreli yolu için
    for komut in kurulum.split(";"):
        satirlar = [s for s in komut.splitlines()
                    if not s.strip().startswith("--")]
        govde = "\n".join(satirlar).strip()
        if govde:
            con.execute(govde)

    kontrol_g1(b)
    kontrol_g2(con, b)
    kontrol_g3(b)
    kontrol_g4(b)
    kontrol_ai()

    alinan = sum(s[1] for s in SONUCLAR)
    tam = sum(s[2] for s in SONUCLAR)
    print("\n" + "=" * 64)
    print(f"TOPLAM (otomatik kontrol edilen kısım): {alinan}/{tam}")
    print("Yorumlar ve AI köşesi asistan tarafından ayrıca")
    print("değerlendirilir.")
    print("=" * 64)

    ozet = os.environ.get("GITHUB_STEP_SUMMARY")
    if ozet:
        with open(ozet, "a", encoding="utf-8") as f:
            f.write("## Föy 10 — Otomatik Değerlendirme\n\n")
            f.write("| Bileşen | Puan | Açıklama |\n|---|---|---|\n")
            for gorev, a, tp, m in SONUCLAR:
                f.write(f"| {gorev} | {a}/{tp} | {m} |\n")
            f.write(f"| **Toplam** | **{alinan}/{tam}** | |\n")

    sys.exit(0 if alinan == tam else 1)


if __name__ == "__main__":
    main()
