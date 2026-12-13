-- =====================================================
-- Föy 10 / Görev 4 — Aynı verinin PostgreSQL'e yüklenmesi — HAZIR
-- Önce DuckDB kurulumunu bitirin (ziyaretler.csv oluşmuş olmalı), sonra:
--   docker exec -i vtys-postgres psql -U vtys -d vtysdb < sql/pg_kurulum.sql
-- 4-5 milyon satırın yüklenmesi ~30-60 sn sürer.
--
-- Not: Bilinçli olarak FK/ek kısıt YOK — toplu analitik yüklemede her
-- satır başına kısıt denetimi maliyettir; bu da bir tasarım kararıdır
-- (savunmada sorulabilir).
-- =====================================================
DROP TABLE IF EXISTS ziyaretler;
DROP TABLE IF EXISTS subeler;

CREATE TABLE subeler (
    sube_id     INTEGER PRIMARY KEY,
    sehir       VARCHAR(30),
    acilis_yili SMALLINT
);
CREATE TABLE ziyaretler (
    giris_id BIGINT PRIMARY KEY,
    sube_id  INTEGER,
    uye_id   INTEGER,
    tarih    DATE,
    sure_dk  SMALLINT,
    gelir    INTEGER
);

COPY subeler   FROM '/veri/subeler.csv'    WITH (FORMAT csv, HEADER true);
COPY ziyaretler FROM '/veri/ziyaretler.csv' WITH (FORMAT csv, HEADER true);

SELECT COUNT(*) AS satir_sayisi FROM ziyaretler;
