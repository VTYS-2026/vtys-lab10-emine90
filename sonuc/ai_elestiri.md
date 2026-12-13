Araç: Claude (Anthropic), 13.12.2026

## İstem

"5 milyon satırlık ziyaret verisi üzerinde günlük analitik raporlar çalıştıracağım; PostgreSQL yavaş kaldı. Ne kullanmalıyım?"

## Modelin cevabı (olduğu gibi)

> 5 milyon satır aslında "büyük veri" sayılmaz; araç değiştirmeden önce birkaç seçeneğe bakmanızı öneririm:
>
> 1. **Önce PostgreSQL'i iyileştirin:** Raporlarda kullanılan sütunlara (tarih, şube) indeks ekleyin, `EXPLAIN ANALYZE` ile planı inceleyin. Günlük raporlar için **materialized view** oluşturup gece `REFRESH` edin; tabloyu tarihe göre **partition**'layın. `work_mem` ve paralel sorgu ayarlarını artırın.
> 2. **Kolonar bir analitik motor ekleyin:** Okuma ağırlıklı raporlar için sütun yönelimli bir motor çok daha hızlıdır:
>    - **DuckDB:** Gömülü, sunucusuz; veriyi Parquet'e aktarıp doğrudan sorgulayabilirsiniz.
>    - **ClickHouse:** Yüksek performanslı kolonar sunucu; büyüme bekliyorsanız iyi bir seçim.
>    - **PostgreSQL eklentileri:** Citus (dağıtık/kolonar) veya TimescaleDB (zaman serisi).
> 3. **Bulut veri ambarı:** BigQuery, Snowflake veya Amazon Redshift ölçeklenebilir ve yönetimlidir; veri büyümeye devam edecekse uzun vadede mantıklı olabilir.
> 4. **Apache Spark** gibi dağıtık sistemler bu ölçek için gereğinden ağırdır; ancak veri yüzlerce GB–TB'a çıkarsa düşünülebilir.
>
> **Özet:** Önce indeks + materialized view deneyin; yetmezse DuckDB veya ClickHouse gibi kolonar bir motora geçin.

## Eleştirim

**1. Doğru teşhis var ama ölçüm istemiyor.** Model Spark'ı ve Hadoop'u bu ölçek için ağır bulup eledi ve DuckDB'yi andı; bu iyi. Ancak "PostgreSQL yavaş kaldı" cümlesini sorgulamadan kabul etti; ne kadar yavaş, hangi sorgu, kaç saniye diye hiç sormadı. Benim ölçümümde 2.1 raporu (şehir başına gelir, 4.541.053 satır) Postgres'te zaten ~330-350 ms sürdü, DuckDB'de ~80 ms. Yani bu ölçekte Postgres "kullanılamaz" değil, sadece kolonar motordan ~4 kat yavaş. Günde birkaç kez çalışan bir rapor için 0,3 saniye çoğu zaman sorun bile değildir; asıl soru raporun ne sıklıkta ve ne kadar eşzamanlı çalıştığıdır. Model bunu sormadan dört farklı mimari önerdi.

**2. Seçenekleri aynı ağırlıkta sunuyor, işletim maliyetini söylemiyor.** DuckDB, ClickHouse, Citus, BigQuery, Snowflake ve Redshift tek listede yan yana duruyor; oysa maliyetleri çok farklı. DuckDB tek dosya, sunucu yok, kurulumu bir komut; benim deneyimde 4,5M satırı üretip Parquet/CSV'ye aktarmak dahil her şey ~7 sn sürdü ve Parquet dosyası sadece 34 MB. ClickHouse ya da Citus ise ayrı bir sunucu veya küme demek: kurulum, yedekleme, izleme, güncelleme, ağ gecikmesi ve bunları yapacak bir kişi. Bulut veri ambarları da sorgu başına para ve verinin dışarı taşınması anlamına geliyor. Model "büyüme bekliyorsanız" diyerek ClickHouse'u ve bulut ambarlarını gelecekteki bir ihtimal için öneriyor; bu, ölçüme değil modaya dayalı bir tavsiye.

**3. Materialized view önerisi isabetli ama eksik.** Gece yenilenen bir materialized view günlük rapor için gerçekten iyi bir ilk adım ve OLTP veritabanına hiç yeni araç eklemiyor. Ama model, aynı tabloya gündüz turnike yazmaları gelirken ağır `REFRESH`'in OLTP yükünü etkileyeceğini söylemiyor. Bizim vardığımız ayrım daha temiz: yazma trafiği Postgres'te kalır, gece Parquet'e aktarılan kopya DuckDB ile raporlanır (OLTP / OLAP ayrımı).

**Ölçekleme açısından:** Kitabın 6. ünitesindeki terimlerle, bu haftaki deney **dikey ölçeklemenin** (tek makinede daha iyi motor ve format) sınırlarını test etti ve sınıra yaklaşmadık bile: 4,5M satır, tek dizüstünde 80 ms. **Yatay ölçekleme** (birden çok makine, Spark gibi) veri tek makinenin diskine ya da belleğine sığmadığında (yüzlerce GB-TB), tek makinenin taraması kabul edilemez sürelere çıktığında veya çok yüksek eşzamanlı yük olduğunda gerçekten gerekir. O noktaya kadar küme kurmak; ağ, koordinasyon ve bakım maliyetini hiçbir kazanç olmadan ödemek demektir.
