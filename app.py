import os
import streamlit as st
from src.main import run as run_pipeline
from src.db import ENGINE
from sqlalchemy import text
from dotenv import  load_dotenv
load_dotenv()

st.set_page_config(page_title="MASAK Watchbot", layout="wide")
st.title("MASAK Watchbot — Local (Sim)")

st.sidebar.header("Ayarlar")
db_url = os.getenv("DATABASE_URL", "sqlite:///masak_watch.db")
st.sidebar.write("DATABASE_URL:", db_url)
st.sidebar.write("SIMULATE:", os.getenv("SIMULATE","0"))
st.sidebar.write("SEED_CUSTOMERS:", os.getenv("SEED_CUSTOMERS","0"))

if st.sidebar.button("Taramayı şimdi çalıştır"):
    with st.spinner("Çalışıyor..."):
        run_pipeline()
    st.success("Bitti.")

st.header("Özet")
with ENGINE.begin() as con:
    src_cnt = con.execute(text("SELECT COUNT(*) FROM source_documents")).scalar()
    raw_cnt = con.execute(text("SELECT COUNT(*) FROM raw_entities")).scalar()
    match_cnt = con.execute(text("SELECT COUNT(*) FROM matches")).scalar()
st.metric("Kaynak doküman", src_cnt)
st.metric("Ham kişi kaydı", raw_cnt)
st.metric("Eşleşmeler", match_cnt)

st.header("Son 20 eşleşme")
with ENGINE.begin() as con:
    rows = con.execute(text("""    SELECT m.created_at, m.customer_id, w.id as watch_id
    FROM matches m JOIN watchlist_items w ON m.item_id=w.id
    ORDER BY m.created_at DESC LIMIT 20
    """))
if rows:
    st.table([dict(r._mapping) for r in rows])
else:
    st.info("Henüz eşleşme yok.")
