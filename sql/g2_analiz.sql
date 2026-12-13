-- =====================================================
-- Föy 10 / Görev 2 — Analitik sorgular (DuckDB)
-- Her sorguyu ilgili "-- Soru 2.x" başlığının ALTINA yazın;
-- çıktıları sonuc/g2.txt dosyasına kaydedin.
-- =====================================================

-- Soru 2.1
-- (Şehir başına toplam gelir — çoktan aza)
SELECT s.sehir, SUM(z.gelir) AS toplam_gelir
FROM ziyaretler z
JOIN subeler s ON z.sube_id = s.sube_id
GROUP BY s.sehir
ORDER BY toplam_gelir DESC;


-- Soru 2.2
-- (Yıllara göre ziyaret sayısı — yıla göre sıralı)
SELECT YEAR(tarih) AS yil, COUNT(*) AS ziyaret_sayisi
FROM ziyaretler
GROUP BY yil
ORDER BY yil;


-- Soru 2.3
-- (En çok ziyaret alan 5 şubenin sube_id'si ve ziyaret sayısı)
SELECT sube_id, COUNT(*) AS ziyaret_sayisi
FROM ziyaretler
GROUP BY sube_id
ORDER BY ziyaret_sayisi DESC
LIMIT 5;


-- Soru 2.4
-- (Şehir başına toplam ziyaret süresi (sure_dk) — çoktan aza)
SELECT s.sehir, SUM(z.sure_dk) AS toplam_sure_dk
FROM ziyaretler z
JOIN subeler s ON z.sube_id = s.sube_id
GROUP BY s.sehir
ORDER BY toplam_sure_dk DESC;

