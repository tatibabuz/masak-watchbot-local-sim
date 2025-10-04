# dedup_matches.py
from dotenv import load_dotenv
load_dotenv()

from sqlalchemy import text
from src.db import ENGINE

backend = ENGINE.url.get_backend_name()
print(f"DB backend: {backend}")

with ENGINE.begin() as con:
    # Önce durum
    before = con.execute(text("""
        SELECT COUNT(*) FROM matches
    """)).scalar()
    dups = con.execute(text("""
        SELECT COUNT(*) FROM (
          SELECT customer_id, item_id, COUNT(*) AS n
          FROM matches
          GROUP BY customer_id, item_id
          HAVING COUNT(*) > 1
        )
    """)).scalar()
    print(f"Önce toplam satır: {before}, tekrar eden çift sayısı: {dups}")

    # 1) Tekrarları sil
    if backend == "sqlite":
        con.execute(text("""
        DELETE FROM matches
        WHERE rowid NOT IN (
          SELECT MIN(rowid)
          FROM matches
          GROUP BY customer_id, item_id
        );
        """))
    else:  # Postgres
        con.execute(text("""
        DELETE FROM matches m1
        USING matches m2
        WHERE m1.ctid > m2.ctid
          AND m1.customer_id = m2.customer_id
          AND m1.item_id = m2.item_id;
        """))

    # 2) UNIQUE index (müşteri + watch bir kere)
    if backend == "sqlite":
        con.execute(text("""
        CREATE UNIQUE INDEX IF NOT EXISTS ux_matches_cust_item
        ON matches(customer_id, item_id);
        """))
    else:
        con.execute(text("""
        DO $$
        BEGIN
          IF NOT EXISTS (
            SELECT 1 FROM pg_indexes
            WHERE schemaname='public' AND indexname='ux_matches_cust_item'
          ) THEN
            CREATE UNIQUE INDEX ux_matches_cust_item
            ON matches(customer_id, item_id);
          END IF;
        END$$;
        """))

    # Son durum
    after = con.execute(text("SELECT COUNT(*) FROM matches")).scalar()
    left_dups = con.execute(text("""
        SELECT COUNT(*) FROM (
          SELECT customer_id, item_id, COUNT(*) AS n
          FROM matches
          GROUP BY customer_id, item_id
          HAVING COUNT(*) > 1
        )
    """)).scalar()

print(f"Sonra toplam satır: {after}, kalan tekrar eden çift sayısı: {left_dups}")
print("Temizlik ve indeksleme tamamlandı ✅")
