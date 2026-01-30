import pandas as pd
from datetime import datetime
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
from etl.etl import laske_nopeus, connect_db

# 🔹 Testaa nopeuden laskentafunktio
def test_laske_nopeus_calculates_correctly():
    df = pd.DataFrame({
        "timestamp": [
            datetime(2023, 1, 1, 12, 0, 0),
            datetime(2023, 1, 1, 12, 0, 10)
        ],
        "x_cm": [0, 300],
        "y_cm": [0, 400],
    })

    result = laske_nopeus(df)

    assert len(result) == 1
    assert round(result["aikaero_s"].iloc[0], 2) == 10.0
    assert round(result["paikkaero"].iloc[0], 2) == 500.0
    assert round(result["nopeus"].iloc[0], 2) == 50.0

# 🔹 Testaa tietokantayhteys (toimii vain jos yhteys oikeasti saatavilla)
def test_connect_db_succeeds(monkeypatch):
    monkeypatch.setenv("DB_HOST", "localhost")
    monkeypatch.setenv("DB_PORT", "5432")
    monkeypatch.setenv("DB_NAME", "mydatabase")
    monkeypatch.setenv("DB_USER", "myuser")
    monkeypatch.setenv("DB_PASSWORD", "mypassword")

    conn = None
    try:
        conn = connect_db()
        assert conn is not None
    finally:
        if conn:
            conn.close()