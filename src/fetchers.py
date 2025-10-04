import os, time, hashlib, os, requests
from sqlalchemy import text
from .db import ENGINE

MASAK_URLS = [
    # Gerçeğe geçince burayı doldur
]

def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()

from sqlalchemy import text
from .db import ENGINE

def save_source(url, content, filetype):
    import os, time, hashlib
    sha = hashlib.sha256(content).hexdigest()
    name = f"{int(time.time())}_{sha[:10]}.{filetype}"
    os.makedirs("./data", exist_ok=True)
    path = os.path.join("./data", name)
    with open(path, "wb") as f:
        f.write(content)

    with ENGINE.begin() as con:
        existing = con.execute(
            text("SELECT id FROM source_documents WHERE sha256=:s"),
            {"s": sha}
        ).fetchone()

        is_new = existing is None
        if is_new:
            con.execute(
                text("INSERT INTO source_documents(url, sha256, filetype, local_name) "
                     "VALUES(:u,:s,:t,:n)"),
                {"u": url, "s": sha, "t": filetype, "n": name}
            )
            if ENGINE.url.get_backend_name() == "sqlite":
                rid = con.execute(text("SELECT last_insert_rowid()")).scalar()
            else:
                rid = con.execute(text("SELECT LASTVAL()")).scalar()
        else:
            rid = existing[0]

    # >>> DÖNÜŞ HER ZAMAN 4'LÜ <<<
    return rid, path, filetype, is_new


def fetch_all():
    results = []
    if os.getenv("SIMULATE", "0") == "1":
        html1 = b"""
        <html><body>
        <table>
          <tr><th>Ad Soyad</th><th>TCKN</th><th>Pasaport</th></tr>
          <tr><td>Mehmet Yilmaz</td><td>12345678901</td><td></td></tr>   <!-- C101 -->
          <tr><td>Ayse Kaplan</td><td>23456789012</td><td></td></tr>     <!-- C102 -->
          <tr><td>John Doe</td><td></td><td>P9876543</td></tr>           <!-- C103 -->
          <tr><td>Fatma Demir</td><td>34567890123</td><td></td></tr>     <!-- C104 -->
          <tr><td>Ahmet Canpolat</td><td>45678901234</td><td>TRX123456</td></tr> <!-- C105 -->
          <tr><td>Elif Celik</td><td>56789012345</td><td></td></tr>      <!-- C106 -->
        </table>
        </body></html>
        """
        results.append(save_source("sim://html1", html1, "html"))
        return results

    for url in MASAK_URLS:
        r = requests.get(url, timeout=30)
        ct = (r.headers.get("Content-Type") or "").lower()
        if "pdf" in ct or url.lower().endswith(".pdf"):
            results.append(save_source(url, r.content, "pdf"))
        else:
            results.append(save_source(url, r.content, "html"))
    return results
