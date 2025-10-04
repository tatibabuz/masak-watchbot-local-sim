-# MASAK Watchbot (Offline SIMULATE)

Offline demo/simülasyon modunda çalışan AML watchlist eşleştirme aracı.

## Özellikler
- SIMULATE=1 ile yerelde örnek veri (C101–C106) üstünde çalışır
- SQLite veritabanı
- `watchlist_items.fingerprint` UNIQUE
- `matches(customer_id, item_id)` UNIQUE + UPSERT ile `created_at` güncellenir

## Kurulum
```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
mkdir -p local

