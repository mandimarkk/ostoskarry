"""
ETL-skripti, joka lukee CSV:t, siivoaa datan ja vie sen PostgreSQL:ään. 


Funktiot:
    - **create_table_if_not_exists(conn)**: Luo sorted-taulun, jos sitä ei ole.
    - **connect_db()**: Yhdistää tietokantaan.
    - **process_file(file_path, conn)**: Lukee ja puhdistaa CSV-tiedoston sekä vie puhdistetun datan tietokantaan.
    - **mark_file_as_processed(file_path)**: Siirtää käsitellyn tiedoston arkistoon data kansiosta. 
    - **main()**: Suorittaa koko ETL-prosessin.

    
Kirjastot: 
    - **os, glob, shutil**: Tiedostojärjestelmäoperaatiot. 
    - **psycopg2**: PostgreSQL-tietokantayhteyttä varten ja execute_values suurten datamäärien tehokkaaseen inserttiin.
    - **shapely.geometry**: Piste- ja alueoperaatiot. 
    - **datetime.time**: Aikaleimojen aikasuodatus. 
    - **pandas, numpy**: Taulukkomuoto ja numeerinen laskenta.

Konfiguraatiovakiot:
    - **CSV_INPUT_DIR**: Hakemisto käsiteltäville CSV-tiedostoille
    - **CSV_PROCESSED_DIR**: Hakemisto käsitellyille tiedostoille
    - **STORE_POLY**: Kaupan alueen polygon
    - **LATAUSASEMA_POLY**: Latausasemien alue bufferoituna 60 yksikköön
    - **NOPEA_RAJA**: Nopeuden suodatuskynnys (cm/s)
    - **MINIMI_ETAISYYS**: Etäisyysnopeussuodatuksen minimikynnys (cm)
"""

import os
import glob
import pandas as pd
import psycopg2
import shutil
from psycopg2.extras import execute_values
from shapely.geometry import Point, Polygon
from datetime import time
import numpy as np


CSV_INPUT_DIR = "/app/data"
CSV_PROCESSED_DIR = "/app/processed_data"

STORE_POLY = Polygon([
    (-759, 0), (10406, 0), (10406, 5220), (-759, 5220)
])

LATAUSASEMA_POLY = Polygon([
    (-759, 2240),
    (960, 2240),
    (960, 5220),
    (-759, 5220)
]).buffer(60)

NOPEA_RAJA = 190 
MINIMI_ETAISYYS = 130 

def create_table_if_not_exists(conn):
    """
    Luo tarvittaessa taulun sorted_data tietokantaan. 

    Parametrit:
        conn (psycopg2.connection): Avoin tietokantayhteys. 
    """    
    cur = conn.cursor()
    create_table_query = """
    CREATE TABLE IF NOT EXISTS sorted_data (
        node_id   INTEGER,
        timestamp TIMESTAMPTZ,
        x         NUMERIC,
        y         NUMERIC,
        z         NUMERIC,
        status    VARCHAR(20)
    );
    """
    cur.execute(create_table_query)
    conn.commit()
    cur.close()

def connect_db():
    """
    Muodostaa yhteyden PostgreSQL-tietokantaan.

    Ympäristömuuttujat:
        DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD

    Palauttaa:
        **psycopg2.connection**: Avattu tietokantayhteys, suljettava kutsujan toimesta. 
    """
    conn = psycopg2.connect(
        host=os.environ["DB_HOST"],
        port=os.environ["DB_PORT"],
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"]
    )
    return conn

def laske_nopeus(df):
    """
    Lisää DataFrameen sarakkaat aika-ero_s, paikkaero ja nopeus. 

    Tämä funktio laskee erotukset ja palauttaa Dataframen, 
    jota process_file käyttää nopeussuodatuksessa. 

    Parametrit:
        - **df (pandas.Dataframe)**: DataFrame, jossa on sarakkeet:


            ['timestamp', 'x_cm', 'y_cm']

    Palauttaa:
        - **pandas.Dataframe**: Sama DataFrame ilman NaN-rivejä, sisältäen: 
            - **aikaero_s**: erotus sekunteina
            - **paikkaero**: etäisyys cm 
            - **nopeus**: cm/s 
    """
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    df['aikaero_s'] = df['timestamp'].diff().dt.total_seconds()
    df['paikkaero'] = np.sqrt((df['x_cm'].diff())**2 + (df['y_cm'].diff())**2)
    df['nopeus'] = df['paikkaero'] / df['aikaero_s']
    df.dropna(subset=['aikaero_s', 'paikkaero', 'nopeus'], inplace=True)
    return df

def process_file(file_path, conn):
    """
    Lukee, puhdistaa ja vie CSV-tiedoston datan tietokantaan. 

    Prosessit:
        1. Lukee CSV-tiedoston ja pudottaa sarakkeen "q", jos se on olemassa.
        2. Kopioi x, y -> x_cm, y_cm. 
        3. Määrittää 'status'-sarakkeen arvot:
            - 'valid' / 'outlier' STORE_POLY:n mukaan 
            - 'latausasema' LATAUSASEMA_POLY:n mukaan 
            - 'irrelevant' kaupan aukioloaikojen ulkopuolla 
            - 'outlier' liian suurilla nopeuksilla 
        4. Vie tiedot tauluun sorted_data. 

    Parametrit:
        - **file_path (str)**: Polku käsiteltävään CSV-tiedostoon.
        - **conn (psycopg2.extensions.connection)**: Avoin tietokantayhteys. 
    
    Poikkeukset:
        - **psycopg2.Error**: Tietokantaoperaatioiden virheet. 
    """    
    df = pd.read_csv(file_path, parse_dates=["timestamp"])
    df = df.drop(columns=["q"], errors="ignore")

    df["x_cm"] = df["x"]
    df["y_cm"] = df["y"]

    df['status'] = df.apply(
        lambda r: 'valid' if STORE_POLY.contains(Point(r.x_cm, r.y_cm)) else 'outlier',
        axis=1
    )

    df.loc[(df['status'] == 'valid') &
       (df.apply(lambda r: LATAUSASEMA_POLY.contains(Point(r.x_cm, r.y_cm)), axis=1)),
       'status'] = 'latausasema'
    
    df['timestamp'] = pd.to_datetime(df['timestamp'], utc=True)
    df['timestamp_local'] = df['timestamp'].dt.tz_convert('Europe/Helsinki')

    open_time = time(9, 0)
    close_time = time(21, 0)
    df.loc[(df['status'] == 'valid') &
           ((df['timestamp_local'].dt.time < open_time) |
            (df['timestamp_local'].dt.time >= close_time)), 'status'] = 'irrelevant'


    df = laske_nopeus(df)
    df.loc[(df['status'] != 'outlier') &
           (df['nopeus'] > NOPEA_RAJA) &
           (df['paikkaero'] >= MINIMI_ETAISYYS), 'status'] = 'outlier'


    tuples = [
        (row.node_id, row.timestamp, row.x_cm, row.y_cm, row.z, row.status)
        for row in df.itertuples(index=False)
    ]
    insert_query = """
      INSERT INTO sorted_data
        (node_id, timestamp, x, y, z, status)
      VALUES %s
    """
    cur = conn.cursor()
    execute_values(cur, insert_query, tuples)
    conn.commit()
    cur.close()
    
    print(f"Data tiedostosta {file_path} viety onnistuneesti.")

def mark_file_as_processed(file_path):
    """
    Siirtää käsitellyn CSV-tiedoston processed_data arkistohakemistoon.

    Parametrit:
        **file_path (str)**: Polku käsiteltävään CSV-tiedostoon.
    
    Poikkeukset:
        **Exception**: Jos tiedonsiirto epäonnistuu.
    """    
    base_name = os.path.basename(file_path)
    new_path = os.path.join(CSV_PROCESSED_DIR, base_name)
    print(f"Yritetään siirtää {file_path} -> {new_path} shutil.move()-funktiolla")
    try:
        shutil.move(file_path, new_path)
        print(f"Tiedosto {file_path} siirretty onnistuneesti.")
    except Exception as e:
        print(f"Virhe tiedoston {file_path} siirrossa: {e}")

def main():  
    """
    Käynnistää ETL-prosessin:


    1. Tietokantayhteys


    2. Taulun luonti


    3. CSV-tiedostojen käsittely silmukassa 


    4. Yhteyden sulku

    Poikkeukset:
        **Exception**: Tulostaa virheen tapahtuneen ja tekee conn.rollback() jotta voidaan jatkaa seuraavien tiedostojen käsittelyä. 
    """     
    print("🚀 Starting ETL processing...", flush=True)
    conn = connect_db()

    create_table_if_not_exists(conn)
    
    files = glob.glob(os.path.join(CSV_INPUT_DIR, "*.csv"))
    print("Käsiteltävät tiedostot:", files, flush=True)
    
    if not files:
        print("Ei uusia tiedostoja käsiteltäväksi.")
    else:
        for file_path in files:
            try:
                process_file(file_path, conn)
                mark_file_as_processed(file_path)
            except Exception as e:
                print(f"Virhe tiedoston {file_path} käsittelyssä: {e}")
                conn.rollback()  

    conn.close()

if __name__ == "__main__":
    # Ajaa pääfunktion Docker-kontissa.
    main()

