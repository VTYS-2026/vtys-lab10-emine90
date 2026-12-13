# Föy 10 — Büyük Veri ve Dağıtık Sistemler

Modern Veritabanı Yönetim Sistemleri — Laboratuvar teslim deposu.
Görevlerin tam açıklaması **Föy 10 PDF**'indedir; bu dosya kısa bir hatırlatmadır.

## Bu hafta

FıratFit zincirleşti: **80 şube, 3 yıl, size özel 4–5 milyon turnike kaydı.**
Bu ölçeği tek makinede, **DuckDB** ile (sunucusuz, kolonar analitik motor)
saniyeler içinde sorgulayacak; CSV ile Parquet'i yarıştıracak ve aynı veriyi
PostgreSQL'le yüzleştireceksiniz.

## Kurulum

DuckDB tek dosyalık bir araçtır, sunucu gerektirmez:

```bash
# macOS:   brew install duckdb
# Linux:   curl https://install.duckdb.org | sh
# Windows: winget install DuckDB.cli
duckdb --version
```

## Hızlı başlangıç

```bash
echo "230541001" > ogrno.txt              # kendi numaranız
python3 veri/uret.py 230541001            # kendi numaranız → kurulum betiği
duckdb veri/firatfit.duckdb               # veritabanı dosyasıyla aç
```

DuckDB kabuğunda:

```
.read veri/kurulum.sql     -- 4-5M satır üretilir + parquet/csv dışa aktarılır
.timer on                  -- süre ölçümü için
```

> Üretilen `ziyaretler.csv` ve `.parquet` dosyaları `.gitignore`'dadır:
> **büyük veri Git'e konmaz** — bu da haftanın derslerinden biridir.

## Depo yapısı

| Yol | Ne |
|---|---|
| `ogrno.txt` | Öğrenci numaranız |
| `veri/uret.py` | Size özel kurulum betiği üreteci |
| `sql/g2_analiz.sql` | Görev 2 — analitik sorgularınız |
| `sql/pg_kurulum.sql` | Görev 4 — Postgres'e yükleme (HAZIR) |
| `sonuc/` | Transkriptler ve AI köşesi |


## Push etmeden önce kendinizi kontrol edin

Değerlendiriciyi kendi bilgisayarınızda çalıştırabilirsiniz — GitHub'daki ile
**aynı dosya, aynı puan**:

```bash
docker compose run --rm kontrol
```

Ekrana görev görev puanınız ve eksikleriniz düşer. İlk çalıştırma imaj ve
paket indirmesiyle bir dakikayı bulabilir, sonrakiler yarım dakikanın altında
kalır (değerlendirici 4-5 milyon satırı sıfırdan yeniden üretir). Ayrıca bir
şey kurmanız gerekmez; Docker zaten kurulu.

**Önce burada tam puan alın, sonra push edin.** Her push GitHub'da sınıfın
ortak Actions kotasından dakika harcar; deneme-yanılmayı buraya taşırsanız
kota dönem sonuna kadar yeter.

## Teslim

```bash
git add ogrno.txt sql/ sonuc/
git commit -m "Foy 10 teslimi"
git push
```

Değerlendirici, veriyi CI'da sizin formülünüzle yeniden üretir; tüm sayılar
size özeldir.
