"""
Kävijäanalyysi-moduuli

Tämä ohjelma sisältää funktioita ja apurakenteita kävijädatan analysointiin ja visualisointiin.
Ohjelma mahdollistaa käyntimäärien, käyntien keston, laaturaportoinnin sekä osastokohtaisen analyysin muodostamisen tietokantadatasta.

Toiminnot:
    - Kuukausi- ja päivätason käyntimäärien haku
    - Käyntien keston laskenta
    - Datan laatuanalyysi
    - Suosituimpien ja vähiten suosittujen alueiden analyysi
    - Datan visualisoinnit

Riippuvuudet: Pandas, GeoPandas, Matplotlib, Seaborn, NumPy, Shapely, Warnings, OS, Streamlit, SQLAlchemy, XML, SciPy

"""


import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
from shapely.geometry import Polygon
import warnings
import os
import streamlit as st
from sqlalchemy.engine import Engine  # Tämä tarvitaan tyypityksiin
import xml.etree.ElementTree as ET
from scipy import stats


warnings.filterwarnings('ignore')



def laske_kayntikerrat_kuukausittain_sql(engine, year):
    """
    Laskee päivittäiset ostoskäyntien lukumäärät tietylle vuodelle tietokannasta.

    
    Hakee vain rivit, joiden Status-sarakkeen arvo 'latausasema' tai 'valid'.


    SQL-kyselyssä:
        - Merkitään kullekin riville sitä edeltävä ja seuraava status.
        - Luodaan juokseva laskuri, joka kasvaa, kun status-sarakkeen arvo 'valid' seuraa arvoa 'latausasema' (visit_id).
        - Ryhmitellään ja etsitään kunkin käynnin alku- ja loppuaika.
        - Suodatetaan todelliset käynnit (kesto 3 min - 4 h) ja lasketaan, kuinka monta käyntiä per päivä.

        
    Parametrit:
        - **engine(Engine)**: SQLAlchemy-tietokantayhteys.
        - **year(int)**: Vuosi, jolta tiedot haetaan.

        
    Palauttaa:
        - pd.DataFrame: Taulukko, jossa 'date' ja käyntien määrä sarakkeina.
    """
    alku  = f"{year}-01-01 00:00:00"
    loppu = f"{year+1}-01-01 00:00:00"
    engine = engine
    query = """
    WITH events AS (
        SELECT
            node_id,
            timestamp,
            status,
            LAG(status)  OVER w AS prev_status,
            LEAD(status) OVER w AS next_status
        FROM sorted_data
        WHERE status IN ('valid','latausasema')
            AND timestamp >= %(start)s
            AND timestamp <  %(end)s
        WINDOW w AS (PARTITION BY node_id ORDER BY timestamp)
    ),
    tagged AS (
        SELECT
            *,
            SUM(
                CASE WHEN prev_status = 'latausasema' AND status = 'valid'
                    THEN 1 ELSE 0 END
            ) OVER (PARTITION BY node_id ORDER BY timestamp) AS visit_id
        FROM events
    ),
    bounds AS (
        SELECT
            node_id,
            visit_id,
            MIN(CASE WHEN prev_status = 'latausasema' AND status = 'valid'
                    THEN timestamp END)      AS start_ts,
            MIN(CASE WHEN status = 'latausasema' AND visit_id > 0
                    THEN timestamp END)      AS return_ts
        FROM tagged
        GROUP BY node_id, visit_id
    )
    SELECT 
      EXTRACT(MONTH FROM start_ts)::int AS kuukausi,
      COUNT(*) AS visits
    FROM bounds
    WHERE visit_id > 0
      AND return_ts IS NOT NULL
      AND return_ts - start_ts >= INTERVAL '3 minutes'
      AND return_ts - start_ts <= INTERVAL '4 hours'
      AND start_ts >= %(start)s
      AND start_ts <  %(end)s
    GROUP BY kuukausi
    ORDER BY kuukausi;
    """
    params = {"start": alku, "end": loppu}

    if engine is None:
        raise ValueError("Tietokantayhteys ei ole oikein muodostettu")
    return pd.read_sql_query(query, engine, params=params)


def hae_paivataso_visits(engine, year):
    """
    Laskee päivittäiset ostoskäyntien lukumäärät tietylle vuodelle tietokannasta.

    
    Hakee vain rivit, joiden Status-sarakkeen arvo 'latausasema' tai 'valid'.


    SQL-kyselyssä:
        - Merkitään kullekin riville sitä edeltävä ja seuraava status.
        - Luodaan juokseva laskuri, joka kasvaa, kun status-sarakkeen arvo 'valid' seuraa arvoa 'latausasema' (visit_id).
        - Ryhmitellään ja etsitään kunkin käynnin alku- ja loppuaika.
        - Suodatetaan todelliset käynnit (kesto 3 min - 4 h) ja lasketaan käynnit per päivä.

        
    Parametrit:
        - **engine(Engine)**: SQLAlchemy-tietokantayhteys.
        - **year(int)**: Vuosi, jolta tiedot haetaan.

        
    Palauttaa:
        - pd.DataFrame: Taulukko, jossa 'date' ja käyntien määrä sarakkeina.
    """
    alku  = f"{year}-01-01 00:00:00"
    loppu = f"{year+1}-01-01 00:00:00" 
    query = """
    WITH events AS (
        SELECT
            node_id,
            timestamp,
            status,
            LAG(status)  OVER w AS prev_status,
            LEAD(status) OVER w AS next_status
        FROM sorted_data
        WHERE status IN ('valid','latausasema')
            AND timestamp >= %(start)s
            AND timestamp <  %(end)s
        WINDOW w AS (PARTITION BY node_id ORDER BY timestamp)
    ),
    tagged AS (
        SELECT
            *,
            SUM(
                CASE WHEN prev_status = 'latausasema' AND status = 'valid'
                    THEN 1 ELSE 0 END
            ) OVER (PARTITION BY node_id ORDER BY timestamp) AS visit_id
        FROM events
    ),
    bounds AS (
        SELECT
            node_id,
            visit_id,
            MIN(CASE WHEN prev_status = 'latausasema' AND status = 'valid'
                    THEN timestamp END)      AS start_ts,
            MIN(CASE WHEN status = 'latausasema' AND visit_id > 0
                    THEN timestamp END)      AS return_ts
        FROM tagged
        GROUP BY node_id, visit_id
    )
    SELECT
      DATE(start_ts) AS date,
      COUNT(*) FILTER (
        WHERE return_ts - start_ts >= INTERVAL '3 minutes'
          AND return_ts - start_ts <= INTERVAL '4 hours'
      ) AS visits
    FROM bounds
    WHERE visit_id > 0
      AND start_ts >= %(start)s
    GROUP BY date
    ORDER BY date;
    """
    params = {"start": alku, "end": loppu}
    return pd.read_sql_query(query, engine, params=params)


def hae_sessio_durations(engine, year):
    """
    Hakee vain rivit, joiden Status-sarakkeen arvo on 'latausasema' tai 'valid'.

    
    SQL-kyselyssä:
        - Merkitään kullekin riville sitä edeltävä ja seuraava status.
        - Luodaan juokseva laskuri käyntien tunnistukseen (visit_id).
        - Ryhmitellään ja etsitään kunkin käynnin alku- ja loppuhetki.
        - Lasketaan käynnin kesto minuuteissa (EXTRACT(EPOCH FROM (return_ts - start_ts)) / 60.0).
        - Suodatetaan todelliset käynnit (3 min - 4 h).

        
    Parametrit:
        - **engine(Engine)**: SQLAlchemy-tietokantayhteys.
        - **year(int)**: Vuosi, jolta tiedot haetaan.

        
    Palauttaa:
        - pd.DataFrame: Vierailun kestot minuutteina sarakkeessa 'duration_min'.
    """
    alku  = f"{year}-01-01 00:00:00"
    loppu = f"{year+1}-01-01 00:00:00"
    query = """
    WITH events AS (
        SELECT
            node_id,
            timestamp,
            status,
            LAG(status)  OVER w AS prev_status,
            LEAD(status) OVER w AS next_status
        FROM sorted_data
        WHERE status IN ('valid','latausasema')
            AND timestamp >= %(start)s
            AND timestamp <  %(end)s
        WINDOW w AS (PARTITION BY node_id ORDER BY timestamp)
    ),
    tagged AS (
        SELECT
            *,
            SUM(
                CASE WHEN prev_status = 'latausasema' AND status = 'valid'
                    THEN 1 ELSE 0 END
            ) OVER (PARTITION BY node_id ORDER BY timestamp) AS visit_id
        FROM events
    ),
    bounds AS (
        SELECT
            node_id,
            visit_id,
            MIN(CASE WHEN prev_status = 'latausasema' AND status = 'valid'
                    THEN timestamp END)      AS start_ts,
            MIN(CASE WHEN status = 'latausasema' AND visit_id > 0
                    THEN timestamp END)      AS return_ts
        FROM tagged
        GROUP BY node_id, visit_id
    )
    SELECT
      EXTRACT(EPOCH FROM (return_ts - start_ts)) / 60.0 AS duration_min
    FROM bounds
    WHERE visit_id > 0
      AND return_ts IS NOT NULL
      AND return_ts - start_ts >= INTERVAL '3 minutes'
      AND return_ts - start_ts <= INTERVAL '4 hours'
      AND start_ts >= %(start)s
      AND start_ts <  %(end)s;
    """
    params = {"start": alku, "end": loppu}
    return pd.read_sql_query(query, engine, params=params)


@st.cache_data(show_spinner="Haetaan laaturaporttia, pieni hetki...")
def load_data_quality_by_node(_engine):
    """
    Hakee ja laskee datahavaintojen lukumäärät statuksen mukaan jokaiselle node_id:lle.

    
    SQL-kyselyssä:
        - Valitaan rivit, joiden status on 'valid', 'outlier', 'latausasema' tai 'irrelevant'.
        - Ryhmittellään tulokset node_id:n ja statuksen mukaan.
        - Lasketaan havaintojen määrä kutakin yhdistelmää kohden.

        
    Parametrit:
        - _engine (Engine): SQLAlchemy-tietokantayhteys.

        
    Palauttaa:
        - pd.DataFrame: Taulukko, jossa sarakkeet 'node_id', 'status' ja 'count'.
    """
    query = """
        SELECT 
            node_id,
            status,
            COUNT(*) AS count
        FROM sorted_data
        WHERE status IN ('valid', 'outlier', 'latausasema', 'irrelevant')
        GROUP BY node_id, status
        ORDER BY node_id;
    """
    return pd.read_sql(query, _engine)

# Zonet määritelty suosittujen alueiden analyysiä varten
ZONES = {
    "Kassat": [(-679.9, 136.3), (659.6, 156.0), (590.7, 2263.8), (-679.9, 2332.7),
               (-679.9, 2224.4), (-591.2, 2244.1), (-581.4, 1840.3), (-670.0, 1820.6)],
    "Makeiset": [(718.7, 264.3), (1634.7, 264.3), (1644.6, 205.2), (2304.5, 215.1),
                 (2314.3, 1150.8), (699.0, 1219.7)],
    "Pakasteet": [(659.6, 1249.3), (1772.6, 1190.2), (1772.6, 2263.8), (600.5, 2273.6)],
    "Pesuaineet/kodin siivous": [(1782.5, 1190.2), (2550.7, 1209.9), (2531.0, 2263.8), (1792.3, 2293.3)],
    "Ruokatori": [(2324.2, 224.9), (4599.4, 244.6), (4609.3, 1209.9), (2531.0, 1200.0)],
    "Lemmikit": [(2580.3, 1259.1), (4018.3, 1298.5), (4047.8, 2263.8), (2580.3, 2283.5)],
    "Lihatiski": [(4629.0, 224.9), (6076.8, 224.9), (6106.4, 1101.5), (4648.7, 1219.7)],
    "Kylmätuotteet": [(4038.0, 1249.3), (6096.5, 1219.7), (6096.5, 2263.8), (4087.2, 2283.5)],
    "Juomat": [(6155.6, 244.6), (6155.6, 1150.8), (8253.6, 1160.6), (8233.9, 205.2)],
    "Kengät/asusteet": [(6224.6, 1239.4), (7485.3, 1209.9), (7505.0, 2273.6), (6155.6, 2263.8)],
    "Lelut, pelit ja koulutarvikkeet": [(8293.0, 687.9), (8293.0, 1160.6), (7583.8, 1219.7),
                                         (7544.4, 2253.9), (9100.6, 2332.7), (9080.9, 687.9)],
    "Puutarha-alue(kasvit/pihakasvit)": [(9130.2, 559.8), (10075.7, 559.8), (10065.9, 697.7),
                                         (10184.1, 687.9), (10184.1, 2539.6), (9120.3, 2559.3)],
    "Autoilu": [(7564.1, 2322.9), (7633.1, 3603.3), (9061.2, 3573.8), (9100.6, 2391.8)],
    "Sähkö": [(9149.9, 2618.4), (10154.5, 2618.4), (10184.1, 3692.0), (9110.5, 3632.9)],
    "Remontointi/rakentaminen": [(6746.6, 3682.1), (10134.8, 3731.4), (10184.1, 4686.8),
                                 (9642.3, 4736.0), (9632.5, 5248.2), (6854.9, 5258.0)],
    "Sukat/asusteet": [(6667.8, 2549.4), (6648.1, 3603.3), (7593.7, 3623.0), (7534.6, 2470.6)],
    "Vapaa-ajan tuotteet": [(5367.7, 2470.6), (6579.2, 2450.9), (6628.4, 3603.3), (5436.6, 3642.7)],
    "Terveys- ja kosmetiikka": [(2984.1, 2480.5), (2974.3, 3692.0), (5397.2, 3642.7), (5308.6, 2529.7)],
    "Keittiötarvikkeet": [(5436.6, 3751.1), (5377.5, 5238.3), (6766.3, 5208.8), (6667.8, 3692.0)],
    "Pukeutuminen": [(3496.3, 3790.5), (3575.1, 5189.1), (5328.3, 5179.2), (5348.0, 3721.5)],
    "Kodin sisustus": [(1526.4, 3682.1), (3447.0, 3800.3), (3525.8, 5208.8), (1565.8, 5228.5)],
    "Sesonki/kampanja-alue": [(561.1, 2500.2), (531.6, 3012.3), (1772.6, 3041.9), (1772.6, 3623.0),
                              (2915.2, 3721.5), (2915.2, 2470.6)],
}

def get_litshit_by_time(engine: Engine, vuosi: int, kuukausi: int) -> pd.DataFrame:
    """
    Selvittää alueet, joissa asiakkaat viettävät eniten (TOP5) ja vähiten (BOT5) aikaa tietyssä kuukaudessa.

    
    SQL-kyselyssä:
        - Valitaan vain rivit, joiden status on 'valid' ja joilla on määritelty alue (zone)
        - Etsitään kullekin riville edeltävä aikaleima ja alue.
        - Lasketaan millä alueilla viipyminen oli vähintään kaksi peräkkäistä 'valid'-havaintoa (enint. 10 min välein).
        - Summataan kokonaisaika minuutteina per alue, ja rajataan pois "Kassat"-alue.
        - Valitaan viisi aluetta, joilla viivyttiin pisimpään sekä viisi aluetta, joilla viivyttiin vähiten.

        
    Parametrit:
        - **engine(Engine)**: SQLAlchemy-tietokantayhteys.
        - **vuosi(int)**: Vuosi.
        - **kuukausi(int)**: Kuukausi (1-12).

        
    Palauttaa:
        - pd.DataFrame: Taulukko, jossa sarakkeet 'zone', 'total_minutes' ja 'type' (LIT5/SHIT5).
    """
    query = """
        WITH events AS (
            SELECT node_id, timestamp, zone, status,
                   LAG(timestamp) OVER w AS prev_ts,
                   LAG(zone) OVER w AS prev_zone
            FROM sorted_data
            WHERE status = 'valid'
              AND EXTRACT(YEAR FROM timestamp) = {vuosi}
              AND EXTRACT(MONTH FROM timestamp) = {kuukausi}
              AND zone IS NOT NULL
            WINDOW w AS (PARTITION BY node_id ORDER BY timestamp)
        ),
        dwell_time AS (
            SELECT
                node_id,
                prev_zone AS zone,
                EXTRACT(EPOCH FROM (timestamp - prev_ts)) AS seconds
            FROM events
            WHERE zone = prev_zone
              AND prev_zone IS NOT NULL
              AND EXTRACT(EPOCH FROM (timestamp - prev_ts)) < 600
        )
        SELECT zone,
               FLOOR(SUM(seconds) / 60.0)::int AS total_minutes
        FROM dwell_time
        WHERE zone != 'Kassat'
        GROUP BY zone
        ORDER BY total_minutes DESC;
    """
    df = pd.read_sql(query, engine)

    if df.empty:
        return pd.DataFrame(columns=["zone", "total_minutes", "type"])

    lit5 = df.nlargest(5, 'total_minutes').assign(type='LIT5')
    shit5 = df.nsmallest(5, 'total_minutes').assign(type='SHIT5')

    return pd.concat([lit5, shit5], ignore_index=True)

def piirra_yhdistetty_litshit(litshit_1, litshit_2, vuosi1, vuosi2):
    import matplotlib.pyplot as plt
    import seaborn as sns

    fig, axes = plt.subplots(1, 2, figsize=(18, 7), sharey=True)
    max_pisteet = max(litshit_1['total_minutes'].max(), litshit_2['total_minutes'].max())

    for ax, data, vuosi in zip(axes, [litshit_1, litshit_2], [vuosi1, vuosi2]):
        data = data.sort_values('total_minutes', ascending=False)
        sns.barplot(
            data=data,
            x='zone',
            y='total_minutes',
            hue='type',
            dodge=False,
            palette={'LIT5': '#ADD8E6', 'SHIT5': '#1E3F66'},
            ax=ax
        )
        ax.set_ylim(0, max_pisteet * 1.15)
        ax.set_title(f"LIT5 vs SHIT5 ({vuosi})")
        ax.set_xlabel("Alue")
        ax.set_ylabel("Käynnit" if ax == axes[0] else "")
        ax.set_xticklabels(ax.get_xticklabels(), rotation=45, ha='right')
        ax.grid(axis='y', linestyle='--', alpha=0.7)
        ax.legend()
        for container in ax.containers:
            ax.bar_label(container, fmt='%.0f', label_type='edge', padding=3, fontsize=9)

    plt.tight_layout()
    return fig

@st.cache_data(show_spinner="Haetaan käytettävissä olevat vuodet...")
def get_distinct_years(_engine: Engine):
    query = """
        SELECT DISTINCT EXTRACT(YEAR FROM timestamp) AS vuosi
        FROM sorted_data
        WHERE status = 'valid'
        ORDER BY vuosi;
    """
    df = pd.read_sql(query, _engine)
    return df['vuosi'].astype(int).tolist()

# Kävijädatan haku tietokannasta
def hae_kayntiaikaleimat(engine, year):
    csv_path = f"codes/daily_visits_{year}.csv"
    if os.path.exists(csv_path):
        print(f" Ladataan käyntidata CSV:stä ({csv_path})...")
        return pd.read_csv(csv_path, parse_dates=['date'])

    print(f" Ladataan käyntidata tietokannasta ({year})...")
    alku = f"{year}-01-01 00:00:00"
    loppu = f"{year+1}-01-01 00:00:00"

    query = """
    WITH events AS (
        SELECT
            node_id,
            timestamp,
            status,
            LAG(status) OVER w AS prev_status,
            LEAD(status) OVER w AS next_status
        FROM sorted_data
        WHERE status IN ('valid','latausasema')
          AND timestamp >= %(start)s
          AND timestamp <  %(end)s
        WINDOW w AS (PARTITION BY node_id ORDER BY timestamp)
    ),
    tagged AS (
        SELECT *,
            SUM(
                CASE WHEN prev_status = 'latausasema' AND status = 'valid'
                     THEN 1 ELSE 0 END
            ) OVER (PARTITION BY node_id ORDER BY timestamp) AS visit_id
        FROM events
    ),
    bounds AS (
        SELECT
            node_id,
            visit_id,
            MIN(CASE WHEN prev_status = 'latausasema' AND status = 'valid'
                     THEN timestamp END) AS start_ts,
            MIN(CASE WHEN status = 'latausasema' AND visit_id > 0
                     THEN timestamp END) AS return_ts
        FROM tagged
        GROUP BY node_id, visit_id
    )
    SELECT start_ts
    FROM bounds
    WHERE visit_id > 0
      AND return_ts IS NOT NULL
      AND return_ts - start_ts >= INTERVAL '1 minute';
    """

    params = {"start": alku, "end": loppu}
    df = pd.read_sql_query(query, engine, params=params)
    df['start_ts'] = pd.to_datetime(df['start_ts'])
    df['date'] = pd.to_datetime(df['start_ts'].dt.date)

    daily = df.groupby('date').size().rename("visits").reset_index()
    daily['rolling_avg'] = daily['visits'].rolling(window=7).mean()

    daily.to_csv(csv_path, index=False)
    print(f"Tallennettu CSV: {csv_path}")
    return daily
