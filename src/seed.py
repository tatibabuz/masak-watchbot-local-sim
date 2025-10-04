import os
from sqlalchemy import text
from .db import ENGINE

def seed_customers_if_needed():
    if os.getenv("SEED_CUSTOMERS","0") != "1":
        return

    with ENGINE.begin() as con:
        con.execute(text("""
        INSERT OR IGNORE INTO your_customers(customer_id, full_name, tckn, passport_no, birth_date)
        VALUES
        ('C101','MEHMET YILMAZ','12345678901',NULL,'1985-03-12'),
        ('C102','AYŞE KAPLAN','23456789012',NULL,'1978-07-22'),
        ('C103','JOHN DOE',NULL,'P9876543','1990-11-05'),
        ('C104','FATMA DEMİR','34567890123',NULL,'1982-01-15'),
        ('C105','AHMET CANPOLAT','45678901234','TRX123456','1975-09-30'),
        ('C106','ELİF ÇELİK','56789012345',NULL,'2000-04-18')
        """))