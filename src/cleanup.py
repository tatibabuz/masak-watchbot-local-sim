from sqlalchemy import text
from src.db import ENGINE

with ENGINE.begin() as con:
    con.execute(text("""
    WITH d AS (
      SELECT MIN(id) AS keep_id, fingerprint
      FROM watchlist_items
      GROUP BY fingerprint
      HAVING COUNT(*) > 1
    )
    DELETE FROM watchlist_items
    WHERE fingerprint IN (SELECT fingerprint FROM d)
      AND id NOT IN (SELECT keep_id FROM d);
    """))

print("Temizlik tamamlandı ✅")
