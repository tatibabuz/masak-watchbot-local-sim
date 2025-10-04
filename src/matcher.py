from sqlalchemy import text
from rapidfuzz import fuzz
from .db import ENGINE
from .normalizer import norm_name

def _fingerprint(ent: dict) -> str:
    fn = (ent.get("full_name") or "").upper().strip()
    tckn = ent.get("tckn") or ""
    pno  = ent.get("passport_no") or ""
    dob  = (ent.get("birth_date") or "")
    return f"{fn}|{tckn}|{pno}|{dob}"

def _upsert_watch_item(ent: dict) -> int:
    """watchlist_items'i fingerprint ile upsert eder; id döner."""
    fp = _fingerprint(ent)
    backend = ENGINE.url.get_backend_name()

    with ENGINE.begin() as con:
        # 1) Var mı?
        row = con.execute(text(
            "SELECT id FROM watchlist_items WHERE fingerprint=:fp"
        ), {"fp": fp}).fetchone()
        if row:
            # Mevcut kaydın last_seen'ını güncelle
            con.execute(text(
                "UPDATE watchlist_items SET last_seen = CURRENT_TIMESTAMP WHERE id=:id"
            ), {"id": row[0]})
            return row[0]

        # 2) Yoksa ekle
        con.execute(text("""
            INSERT INTO watchlist_items(raw_entity_id, status, first_seen, last_seen, fingerprint)
            VALUES(:rid,'active', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, :fp)
        """), {
            "rid": ent["id"],
            "fp": fp
        })

        # id çek
        if backend == "sqlite":
            new_id = con.execute(text("SELECT last_insert_rowid()")).scalar()
        else:
            new_id = con.execute(text("SELECT currval(pg_get_serial_sequence('watchlist_items','id'))")).scalar()
        return int(new_id)


def save_match(cust, ent, method, score):
    watch_id = _upsert_watch_item(ent)
    backend = ENGINE.url.get_backend_name()

    with ENGINE.begin() as con:
        if backend == "sqlite":
            con.execute(text("""
                INSERT INTO matches(customer_id, item_id, method, score, matched_fields_json, created_at)
                VALUES(:cid, :iid, :m, :s, :mf, CURRENT_TIMESTAMP)
                ON CONFLICT(customer_id, item_id) DO UPDATE SET
                  created_at = excluded.created_at,
                  method = excluded.method,
                  score  = excluded.score,
                  matched_fields_json = excluded.matched_fields_json
            """), {
                "cid": cust["customer_id"],
                "iid": watch_id,
                "m": method,
                "s": int(score),
                "mf": '{"by":"%s"}' % method
            })
        else:
            con.execute(text("""
                INSERT INTO matches(customer_id, item_id, method, score, matched_fields_json, created_at)
                VALUES(:cid, :iid, :m, :s, :mf, CURRENT_TIMESTAMP)
                ON CONFLICT (customer_id, item_id) DO UPDATE SET
                  created_at = EXCLUDED.created_at,
                  method = EXCLUDED.method,
                  score  = EXCLUDED.score,
                  matched_fields_json = EXCLUDED.matched_fields_json
            """), {
                "cid": cust["customer_id"],
                "iid": watch_id,
                "m": method,
                "s": int(score),
                "mf": '{"by":"%s"}' % method
            })
def load_customers():
    with ENGINE.begin() as con:
        rows = con.execute(text("""
        SELECT customer_id, full_name, tckn, passport_no, birth_date
        FROM your_customers
        """)).fetchall()
    return [dict(r._mapping) for r in rows]

def run_matching():
    customers = load_customers()
    by_tckn = {c["tckn"]: c for c in customers if c.get("tckn")}
    by_pass = {c["passport_no"]: c for c in customers if c.get("passport_no")}

    with ENGINE.begin() as con:
        ents = con.execute(text("""
        SELECT id, full_name, tckn, passport_no, birth_date
        FROM raw_entities
        WHERE id NOT IN (SELECT raw_entity_id FROM watchlist_items)
           OR 1=1  -- simülasyonda tekrar parse edileni de yakalayalım
        """)).fetchall()

    for e in ents:
        em = dict(e._mapping)

        # 1) ID exact
        if em.get("tckn") and em["tckn"] in by_tckn:
            save_match(by_tckn[em["tckn"]], em, "id_exact", 100)
            continue
        if em.get("passport_no") and em["passport_no"] in by_pass:
            save_match(by_pass[em["passport_no"]], em, "id_exact", 100)
            continue

        # 2) Fuzzy by name (+dob opsiyonel)
        best = None
        for c in customers:
            if not c.get("full_name"): continue
            s = fuzz.token_sort_ratio(norm_name(c["full_name"]), norm_name(em.get("full_name","")))
            if s >= 92 and (not em.get("birth_date") or c.get("birth_date") == em.get("birth_date")):
                if not best or s > best[0]:
                    best = (s, c)
        if best:
            save_match(best[1], em, "name_fuzzy", best[0])