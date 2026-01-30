# Ostoskärrydatalle käyttöä -projekti (KAMK 2025)

Tässä viiden hengen ryhmäprojektissa jalostettiin Pythonia käyttäen ostoskärryjen sijaintisensorien tuottamaa dataa kauppiaalle hyödylliseen muotoon ja rakennettiin Docker-kontteihin automatisoitu ETL-prosessi, Postgres-tietokanta sekä Streamlit Dashboard, jolla datan visualisointeja pystyi tarkastelemaan.

V. 2026 tämän repositorion sisältämä projekti ei ole tällaisenaan suoritettavissa, koska käytetty Postgres-versio on vanhentunut eikä alkuperäistä dataa ole saatavilla.

Repositoriosta on poistettu myös mm. SCRUM-työskentelyn dokumentointia, joka sisälsi ryhmäläisten henkilökohtaisia tietoja, sekä kurssiarviointiin liittyviä tiedostoja. 

## Repositorion olennainen sisältö

- ../etl/etl.py # Skripti, jolla csv-muotoinen data siivottiin ja ajettiin tietokantaan
- ../codes/tietokantayhteys_moduuli.py # Moduuli, jonka funktioilla voi muodostaa yhteyden tietokantaan ja suorittaa tarpeellisimpia kyselyjä
- ../codes/analyysifunktiot.py # Moduuli, jossa on funktioita datan analysointiin ja visualisointiin
- ../docs/loppuraportti.md # Kattava raportti projektista
- ../streamlit/dashboard.py # Streamlit-sovellus

**Alla arkistointiluontoisesti alkuperäisen repositorion käyttöohjeita. Ohjeet eivät päde tässä repositoriossa.**

# Ohjeita projektin käyttöönottoon ja eri toimintoihin

Näillä ohjeilla saa pystytettyä projektin paikalliskoneelle, avattua MKdocs-dokumentaation, käynnistettyä Streamlit Dashboardin ja ajettua yksikkötestejä.

# UV-paketinhallinnan ja pyproject.toml-tiedoston käyttöönotto omassa virtuaaliympäristössä

Luo projektin juurikansiossa virtuaaliympäristö, jollei sitä ole:

```shell=
python -m venv .venv
```

Ja aktivoi se, aina tarvittaessa!:

```shell=
source .venv/Scripts/activate
```

Ota käyttöön UV:

```shell=
pip install uv
```

Asenna UV:lla riippuvuudet. Seuraava komento lukee ja asentaa projektin riippuvuudet pyproject.toml-tiedostosta ja poistaa paketit, joita pyproject.tomlissa ei ole listattu.

```shell=
uv sync
```

Jos on tarvetta lisätä projektin yhteisiä riippuvuuksia, niitä voi lisätä pyproject.tomliin komennolla

```shell=
uv add
```

# Ympäristön pystyttäminen

Aja projektin juurikansiossa komento

```shell=
docker-compose up
```

# Ympäristön alasajo

Aja projektin juurikansiossa komento

```shell=
docker-compose down
```

# Projektin MKdocs-dokumentaation tarkastelu

Käynnistä mkdocs komentorivillä:

```shell=
mkdocs serve
```

Avaa dokumentaatio selaimessa http://localhost:8000


# Datan siirtäminen tietokantaan
Varmista, että siirrettävä data on ```data``` kansion alla. Ajamalla ympäristön ylös data siivotaan ja siirretään automaattisesti tietokantaan. Data on siiretty onnistuneesti, kun ```data``` kansiosta kaikki
tiedostot on siirtynyt ```processed_data``` kansion alle. 

```shell=
docker-compose up
```

Voit tarkistaa, että kaikki 31 node_id:tä löytyvät ottamalla yhteyden ```docker exec -it postgres-db psql -U myuser -d mydatabase``` PostgreSQL-konttiin ja syöttämällä alla olevan SQL-kyselyn: 
```shell=
SELECT DISTINCT node_id FROM sorted_data;
```


# Streamlit Dashboard
Dashboard käynnistyy automaattisesti konttien käynnistyessä. Sitä pääsee käyttämään selaimessa osoitteessa ```localhost:8501```

# Testien ajaminen kehityskoneella

Testit löytyy kansiorakenteesta ./codes/tests

Jos haluat testata, mene komentorivillä projektin juurikansioon ja kirjoita komentoriville:

```.venv/Scripts/python.exe -m pytest```


