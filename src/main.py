import os
from .db import ensure_schema
from .fetchers import fetch_all
from .parsers import parse_html, parse_pdf
from .matcher import run_matching
from .seed import seed_customers_if_needed
from dotenv import load_dotenv
load_dotenv()

def run():
    ensure_schema()
    seed_customers_if_needed()
    docs = fetch_all()
    for sid, path, ftype, is_new in docs:
        # Simülasyonda "yeni mi?" kontrolünü atla ki her çalıştırmada parse etsin
        if os.getenv("SIMULATE", "0") != "1" and not is_new:
            continue
        if ftype == "html":
            parse_html(sid, path)
        else:
            parse_pdf(sid, path)
    run_matching()
