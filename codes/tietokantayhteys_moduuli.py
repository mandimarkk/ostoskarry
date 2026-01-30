import os
from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError
import pandas as pd

# Yhteysasetukset 
HOST = os.getenv("DB_HOST", "localhost")
DATABASE = os.getenv("DB_NAME", "mydatabase")
USER = os.getenv("DB_USER", "myuser")
PASSWORD = os.getenv("DB_PASSWORD", "mypassword")
PORT = int(os.getenv("DB_PORT", 5432))

def muodosta_engine(host=HOST, tietokanta=DATABASE, kayttaja=USER, salasana=PASSWORD, portti=PORT):
    """
    Tämä funktio muodostaa enginen eli yhteyden tietokantaan käyttäen SQLalchemyn create_engine-funktiota. 

    
    Tämä tapa on yksinkertainen, sillä engine huolehtii yhteyden hallitsemisesta ja on suoraan yhteensopiva Pandasin kanssa.
    

    Parametrit ovat tietokannan yhteysasetukset.

    
    Funktio palauttaa enginen, jota voidaan käyttää tietokannan tietojen käsittelyyn, ja tulostaa viestin yhteyden onnistumisesta tai epäonnistumisesta.
    """
    try:
        # Muodostetaan yhteysosoite 
        yhteysosoite = f"postgresql+psycopg2://{kayttaja}:{salasana}@{host}:{portti}/{tietokanta}"

        # Luodaan engine
        engine = create_engine(yhteysosoite)

        # Testataan yhteys 
        with engine.connect() as connection:
            print("Yhteys muodostettu onnistuneesti!")

        return engine

    except OperationalError as e:
        print(f"Virhe yhdistettäessä tietokantaan: {e}")
        return None
    

def hae_node_id_data(engine, node_id_arvo):
    """
    Tämä funktio hakee kaikki raw_data-taulun rivit, joissa node_id vastaa käyttäjän valitsemaa arvoa.
    
    Parametrit:
        - **engine**: SQLAlchemy-yhteys, jota Pandas käyttää hakeakseen tiedot tietokannasta
        - **node_id_arvo**: käyttäjän valitsema node_id-numero

    
    Pandasin params on turvallinen tapa muodostaa SQL-kysely, koska se estää käyttäjän mahdolliset SQL-injektiot.

    
    Funktio palauttaa Pandas-dataframen tuloksista järjestettynä aikaleiman mukaan.
    """
    query = """
    SELECT * FROM sorted_data
    WHERE node_id = %s
    ORDER BY timestamp;
    """
    df = pd.read_sql_query(query, engine, params=(node_id_arvo,))
    return df


def hae_aikavalilla(engine, alku, loppu):
    """
    Tämä funktio hakee raw_data-taulun rivit aikaleiman perusteella valitulla aikarajauksella.
    

    Parametrit:
        - **engine**: SQLAlchemy-yhteys, jota Pandas käyttää hakeakseen tiedot tietokannasta
        - **alku**: aikavälin alkukohta, ensimmäinen aikaleima
        - **loppu**: aikavälin loppu, viimeinen aikaleima

    
    Pandasin params on turvallinen tapa muodostaa SQL-kysely, koska se estää käyttäjän mahdolliset SQL-injektiot.

    
    Funktio palauttaa Pandas-dataframen tuloksista järjestettynä aikaleiman mukaan.
    """
    query = """
    SELECT node_id, timestamp, x, y, status
    FROM sorted_data
    WHERE timestamp BETWEEN %s AND %s
    ORDER BY node_id, timestamp;
    """
    return pd.read_sql_query(query, engine, params=(alku, loppu))


def hae_koordinaatti_alueelta(engine, x_min, x_max, y_min, y_max):
    """
    Tämä funktio hakee raw_data-taulun rivit, joiden x- ja y-koordinaatit
    ovat halutulla alueella.
    

    Parametrit:
        - **engine**: SQLAlchemy-yhteys, jota Pandas käyttää hakeakseen tiedot tietokannasta
        - **x_min, x_max**: x-koordinaattien väli
        - **y_min, y_max**: y-koordinaattien väli

    
    Pandasin params on turvallinen tapa muodostaa SQL-kysely, koska se estää käyttäjän mahdolliset SQL-injektiot.

    
    Funktio palauttaa Pandas-dataframen tuloksista järjestettynä aikaleiman mukaan.
    """
    query = """
    SELECT * FROM sorted_data
    WHERE x BETWEEN %(x_min)s AND %(x_max)s
    AND y BETWEEN %(y_min)s AND %(y_max)s
    ORDER BY timestamp;
    """
    params = {
        "x_min": x_min,
        "x_max": x_max,
        "y_min": y_min,
        "y_max": y_max
    }
    df = pd.read_sql_query(query, engine, params=params)
    return df