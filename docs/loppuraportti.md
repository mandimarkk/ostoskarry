# Ostoskärryjen sijaintidatan hyödyntäminen: projektin loppuraportti

## 1. Johdanto

Projektissa käsiteltävä data on kerätty UWB-tekniikkaa hyödyntävillä paikannussensoreilla, jotka on kiinnitetty kaupan ostoskärryihin. Data siis esittää sensorien lähettämiä havaintoja ostoskärryjen sijainnista kaupassa.

Projekti toteutettiin toisiinsa yhteydessä olevilla Docker-konteilla, joissa datan suodatusprosessi, PostgreSQL-tietokanta ja Streamlit Dashboard toimivat kukin omassa kontissaan. 


## 2. Perustietoa datasta

### Alkuperäinen data

Alkuperäinen data saatiin 31 csv-tiedostossa, joista kukin sisälsi tietyn sensorin eli noden keräämää dataa.

Alkuperäisen datan havaintorivin sisältämät arvot ovat node_id eli sensorin tunnistenumero, aikaleima (yyyy-mm-dd hh:mm:ss), x-koordinaatti, y-koordinaatti, z-koordinaatti (korkeussuunta) ja q-arvo.

Q-arvo ei ole tämän projektin analyysin kannalta relevantti. Z-koordinaatti on jokaisella datarivillä 0: kerroksen muuttuminen ei ole siis tallentunut dataan, vaikka esitietojen perusteella tiedetään, että kärryt ovat liikkuneet kahden eri kerroksen välillä. 

Aikaleimat ovat UTC-yleisajassa, joten data on muunnettava Helsingin aikaan (+02:00 / +03:00), kun sitä haetaan käsittelyyn. 

### Sensorikohtaiset havaintomäärät


| node_id | count |
| ------- | ----- |
| 3200 | 6489294 |
| 3224 | 6136400 |
| 3240 | 6329160 |
| 42787 | 8 |
| 45300 | 1 |
| 51719 | 9316264 |
| 51720 | 216 |
| 51735 | 9806548 |
| 51751 | 15413742 |
| 51850 | 14959218 |
| 51866 | 11252172 |
| 51889 | 9935556 |
| 51968 | 9081144 |
| 51976 | 15422638 |
| 51992 | 14577198 |
| 52003 | 14383784 |
| 52008 | 88 |
| 52023 | 11367290 |
| 52099 | 10608228 |
| 52535 | 17928924 |
| 53000 | 182 |
| 53011 | 12894406 |
| 53027 | 597 |
| 53130 | 7957284 |
| 53768 | 421 |
| 53795 | 671 |
| 53888 | 592 |
| 53924 | 13756890 |
| 53936 | 17154360 |
| 54016 | 16876036 |
| 64458 | 2 |

**Rivien kokonaismäärä:** 251649314

### Sijaintien visualisointi kaupan pohjakartalle

Datapisteet piirtyvät x- ja y-koordinaattien perusteella alla olevalle pohjakartalle. Todellisuudessa y:n arvo on nolla kaupan yläseinän sisäpinnalla. X:n arvo on nolla vasemmalla sijaitsevien kassojen keskilinjalla.

```
x_offset = 112
y_offset = 27

x_scale = 1141 / 10406
y_scale = 563 / 5220
```

![Kaupan pohjapiirros](kauppa.jpg)

### Paikannustarkkuus

Datalle on laskettu keskimääräinen paikannustarkkuus. Kunkin sensorin keskiarvoinen paikannustarkkuus on selvitetty hyödyntäen yöaikaista dataa, jolloin sensorin voidaan olettaa olleen paikallaan kärryparkissa/latauspisteessä. Paikannustarkkuuden laskemiseksi paikannusdatan havainnoista on suodatettu ne, jotka poikkeavat kärryparkin/latauspisteen koordinaattien ympäristöön paikantuneista havainnoista sekä sijainniltaan että liikkeeltään (nopeus). Paikannustarkkuudeksi saatiin n. 60 cm.

Paikannustarkkuus on laskettu ainoastaan niistä sensoritiedostoista, joiden rivimäärä on miljoonia.

## 3. Tekninen toteutus

### Docker-kontit

Projekti toteutettiin toisiinsa yhteydessä olevilla Docker-konteilla, joissa datan suodatusprosessi, PostgreSQL-tietokanta ja Streamlit Dashboard toimivat kukin omassa kontissaan. Konttirakenteessa varmistetaan ensin tietokantakontin käynnistyminen, jonka jälkeen suodatusprosessi ja Streamlit saavat käynnistyä.

### ETL-prosessi ja rajaukset

Konttien käynnistyessä ETL-prosessi tarkistaa automaattisesti data-kansion sisällön uusien csv-tiedostojen varalta. Havaitut uudet tiedostot viedään tietokantaan uuden status-nimisen sarakkeen kera, joka kertoo jokaisen rivin statuksen. Rivit jaetaan statukseltaan neljään kategoriaan: 

1. outlier eli a) koordinaattien mukaan kaupan ulkopuolelle sijoittuva data tai b) epärealistisen nopeasti liikkuva havainto
2. irrelevant eli kaupan aukioloaikojen ulkopuolinen data
3. latausasema eli latausasema-alueelle sijoittuvat havainnot
4. valid eli kaikki muu: koordinaateiltaan kaupan sisälle sijoittuva, aukioloaikojen puitteisiin ajoittuva data

Suodatukseen käytettyjä rajauksia käsitellään tarkemmin tuonnempana.

### Streamlit Dashboard

Konttien käynnistys käynnistää myös Streamlit-sovelluksen, joka avataan selaimessa osoitteessa `localhost:8501`. Streamlitin kautta tietokannassa olevaa dataa voidaan tarkastella kolmen analyysivälilehden kautta: 1. Datan laatu, 2. Suositut alueet, 3. Kävijämäärät. Mikäli tietokantaan syötetään ETL-prosessin kautta uutta dataa, päivittyvät myös Streamlitin analyysit.

### MkDOCS

Mkdocs otettiin käyttöön n. puolessä välissä projektia, jossa voi tarkastella ryhmän Scrum-menetelmiä ja sieltä löytyy myös kuvia. Sieltä löytyy kattavasti koko projektin dokumentaatio. Scrum-tapaamisten muistiot siirrettiin Gitlab Wikistä repositorion submoduuliksi, jolloin ne saatiin suoraan mkdocsiin mukaan.

Daily Scrumin poissaolevat on kommentoinut wikiin, mutta submoduulissa tuli yhteensopivuusongelma ja osa poissaolevien kommenteista on kadonnut.

### Yksikkötestit 

Yksikkötestit tehtiin vain asiakkaalle meneville koodeille, joita asiakas tarvitsee. Matkan varrella tuli ongelmia, joten seuraavia testejä emme pytyneet tekemään:

 - Streamlit sovellus:
    - Ryhmän streamlitissä oli yhteensopivuus ongelmia koodi kirjastojen kanssa. Streamlitin versio oli liian vanha, joten emme pystyneet tekemään testejä.
    - Yhteensopivuusongelmat ilmeni st.cache_data kohdissa
    - Sovellus logiikka pyörii pääasiassa kuvilla,csv ja tietokannalla.

- ETL-prosessi
    - Funktio käsittelee liian massiivista dataa, joten yksikkötestit ei olleet sopivia tähän. Testit ei ikinä menneet loppuun liiallisen datan takia ja pientä testi dataa ei ollut.
    - ETL-käsittelee paljon ulkoisia riippuvuuksia: tiedostojärjestelmä, tietokanta ja geometriset käsittelyt, joten niitä ei voida testata

- SQL-kyselyt
    - Liian massiivisen tietokannan takia yksikkötestit eivät sopineet tähän, joten ne jätettiin pois
    - SQL-kyselyitä ei voida testata ilman, erikseen rakennettua testitietokantaa, jota meillä ei ole.
    - Näissä kyse oli vain integraatiotasoisesta toiminnallisuudesta

Muuten yksikkötesteillä testattiin vain toimivuutta/visualisointia pinnallisesti ja että lasku funktiot toimii oikein. 
Testattiin seuraavat koodit:
    - analyysifunktiot.py
    - etl.py
    - tietokantayhteys_moduuli.py

Testaukset menivät läpi.

## 4. Havainnot datasta ja datan laatuongelmat

Kuten aiemmasta sensorikohtaista datan määrää esittävästä taulukosta voi havaita, huomattava osa sensoreista on kerännyt vain vähäisen määrän dataa. Karkeasti nodet voidaan nähtävästi luokitella alle 1000 rivin (10 nodea) tai useiden miljoonien rivien (21 nodea) mukaan. 

Vain vähän dataa sisältävät tiedostot herättävät kysymyksiä kyseisistä sensoreista: sensorit ovat ehkä rikki, pois päältä tai epätyypillisessä käytössä. Näiden tiedostojen dataa visualisoidessa nähdään myös, etteivät datapisteet anna kovin kiinnostavaa tietoa, eivät siis esimerkiksi muodosta mitään kokonaisia reittejä. 

Jatkoa ajatellen sensorien toiminta kannattanee tarkistaa. Jos ongelma vaikuttaa jatkuvalta ja yleiseltä, voisi harkita näiden datatiedostojen suodattamista ETL-prosessissa. Tämänhetkisillä tiedoilla - koska emme tiedä syytä näiden tiedostojen vähärivisyyteen, emmekä voi sillä perusteella katsoa niitä virheellisiksi - data on kuitenkin pidetty mukana projektissa poislukien vain 1-2 riviä sisältävät node-tiedostot. Tiedostojen yhteenlaskettu datamäärä muodostaa niin pienen osan koko datasta, ettei sen katsota vaikuttavan liialti datasta tehtäviin jatkohavaintoihin. Analyyseissä data on mahdollista myös node_id:n perusteella rajata niin, että mukaan tulevat vain 21 toimivalta vaikuttavaa sensoria.

### Datan kattavuus vuosien välillä

Vuodelta 2019 dataa on saatavilla lähes koko vuodelta, kun taas vuodelta 2020 data rajoittuu tammikuuhun. Tällainen vinouma tekee luotettavasta vuosivertailusta mahdottoman ja voi johtaa harhaanjohtaviin johtopäätöksiin vuositason analyysissä.

Ajallisen kattavuuden epätasapaino vaikuttaa suoraan keskiarvoihin ja mahdollisiin trendianalyyseihin. Esimerkiksi asiakkaiden määrän oletettu vähentyminen voi selittyä yksinkertaisesti puuttuvalla datalla eikä todellisella käyttäytymisen muutoksella.

### Nopeuden ja sijainnin ongelmat

Data sisältää paljon havaintojen nopeuteen ja sijainnin vaihteluun liittyvää kohinaa. Näitä pyrittiin suodattamaan ETL-prosessissa "liian nopeiden liikkeiden" suodattimen avulla, mutta myöhempien havaintojen mukaan suodatuskoodissa on toimintavirhe, jonka vuoksi se ei suodata kaikkea sitä, mitä pitäisi, eikä sen toimintalogiikka muutenkaan riittäisi suodattamaan kaikkea havaittua kohinaa. Epärealistisia nopeuksia oli nodekohtaisesti yleensä alle 2 % suodattamattomasta datasta. ETL-prosessissa statukseltaan validiksi merkityssä datassa oli edelleen n. 0,1-0.2 % liian nopeita liikkeitä. Lisäksi datassa oli paljon sinänsä realistisella nopeudella liikkuneita havaintoja, joissa sijainti kuitenkin hyppäsi epärealistisia matkoja, eli välistä vaikuttaa puuttuvan sijaintihavaintoja.

Datan laadun ongelmat ilmenivät konkreettisesti esimerkiksi ostoskäyntien pituutta analysoitaessa:

Kuva 1: 10 lyhintä ostoskäyntiä, kun vähimmäiskestoksi on rajattu yksi minuutti.
![alt text](image.png)

Kuva 2: 10 lyhintä ostoskäyntiä, kun vähimmäiskestoksi on määritelty kolme minuuttia, käynneistä on suodatettu 4 m/s ylittävät keskinopeudet ja yli 70 havaintopistettä sisältävät käynnit.
![alt text](image-3.png)

Kuvasta 1 käy ilmi epäluonnollisen suuret keskinopeudet. Molemmat kuvat lisäksi havainnollistavat datassa esiintyvää paikannuksen kohinaa, joka näyttäytyy havaintopisteiden pitkinä siirtyminä tai "sahaavana" liikkeenä.

## 5. Datan suodattaminen ja laadunvarmistus

Ryhmämme päätyi suodattamaan datan lisäämällä tietokantatauluun erillisen status-sarakkeen. Emme halunneet poistaa suodatettua dataa tietokannasta, jotta datan laadun analyysi voitaisiin tehdä koko raakadatasta ja jotta analyysi päivittyisi automaattisesti myös uutta dataa lisättäessä. Statuksen perusteella jatkoanalyysiin voidaan valita vain käyttökelpoinen data.

### Koordinaattien mukaan suodattaminen

Validi data rajautuu kaupan seinien sisäpuolella oleviin datapisteisiin, joiden ulkopuolisista havainnoista valtaosan on oltava vääriä havaintoja, sillä kärryjä tuskin liikutellaan kaukana kaupasta:

![Koordinaattien mukaan rajaaminen](koordinaattien_rajaus.png)

Datasta rajataan latausasemille sijoittuva data, koska kärryt viettävät suuren osan ajasta latausasemilla, mikä ei ole kuitenkaan asiakaskäyttäytymisen kannalta kiinnostavaa:

![Latausaseman rajaaminen](latausasema_rajaus.png)

Latausasemadata ei kuitenkaan ole suoranaisesti virheellistä, ainoastaan epäkiinnostavaa.

### Aikaleiman perusteella suodattaminen

Rajauksia tehdään aikaleiman perusteella niin, että voidaan tarkastella vain kaupan aukioloaikojen puitteissa kerättyä dataa. Aukioloaikoja pystyy analysoimaan datasta visualisoimalla dataa tunneittain ja katsomalla, miten havainnot jakautuvat. Tällä menetelmällä voidaan päätellä ja rajata todennäköisten karkeiden aukioloaikojen ulkopuolelle klo 21-09 välinen "yöaikadata". 

Myös näiden kellonaikojen ulkopuolelta löytyy satunnaisia realistiselta vaikuttavia liikehavaintoja, mutta koska ne eivät toistu säännöllisesti, kyse on todennäköisimmin henkilökunnan liikkeistä aukioloaikojen ulkopuolella. Näiden sisällyttäminen jatkoanalyysiin tässä projektissa ei ollut tarpeellista, koska pyrimme tarkastelemaan erityisesti asiakkaiden liikkeitä.

Aikaleimaa käsitellessä on tärkeää huomioida aikavyöhyke. Raakadatassa aikavyöhyke on +00:00, joten tämä on konvertoitava Helsingin aikaan (+02:00 / +03:00) dataa haettaessa. Pandasin datetime osaa kirjata talvi- ja kesäajan vaihtelun dataan automaattisesti oikein, eikä vaihtelua tarvitse erikseen asettaa.

### Nopeuden perusteella suodattaminen

Datasta pyrittiin suodattamaan "hyppäykset" eli epärealistiset koordinaattimuutokset. Nämä havaitaan arvioimalla realistinen liikkumisnopeus ja sitä nopeammille liikkeille realistinen lyhyt etäisyys, ja suodattamalla ne havainnot, jotka ylittävät nämä molemmat raja-arvot. 

Nopeus on rajattu reippaaseen kävelyvauhtiin **190 cm/s (6,84km/h)**. Lisäksi liikeen vähimmäisetäisyydeksi on määritetty **130 cm**, jossa huomioitu paikannustarkkuuden keskimääräinen heittely n. 60 cm. Näin varmistetaan, etteivät yksittäiset mittausheitot tai kärryn lyhyet nopeat tönäisyt johda virheellisiin nopeustulkintoihin. 

Nopeutta havannoidaan siis **kahden peräkkäisen havainnon välillä** sekä aikaleiman ja sijaintimuutoksen perusteella. Saadun nopeuden perusteella voidaan tunnistaa liikkeet, jotka ylittävät nopeusrajan sekä minimietäisyyden. 

Epärealistisia nopeuksia oli näillä rajauksilla eri nodejen kohdalla erilaisia määriä, yleensä kuitenkin alle 2 % datasta.

### Datan laatu ja visualisointi

Koko datamäärän havainnot ETL-puhdistuksen jälkeen:

* Total rows: 139961529
* Validien prosentuaalinen osuus: 13,79 %
* Outlierien prosentuaalinen osuus: 0,94 %
* Irrelevanttien prosentuaalinen osuus: 1,34 %
* Latausasemadatan prosentuaalinen osuus: 83,93 %

Datapisteiden visualisointi kaupan pohjakartalle ylläolevan jaottelun perusteella selventää osaltaan kategorioita ja niiden sisältämää dataa:

![Data statuksen mukaan](data_statuksen_mukaan.png)

Kuvassa vihreät pisteet edustavat validia dataa, punaiset outliereita, oranssit irrelevantteja ja violetit latausasemadataa.

## 6. Jatkoanalyysit ja visualisoinnit

### Suositut alueet: yksittäisistä datapisteistä käyntiperusteiseen tarkasteluun

Projektin alkuvaiheessa alueanalyysi perustui yksittäisten paikannuspisteiden sijaintiin myymälän sisällä. Alueet eli niin sanotut zone-alueet määriteltiin manuaalisesti pohjakartan perusteella polygonimuotoisina alueina. Alueanalyysi toteutettiin erillisellä Python-logiikalla, eikä tätä tietoa tallennettu tietokantaan. Tarkastelussa huomioitiin ainoastaan se, kuinka monta paikannushavaintoa osui kullekin alueelle tietyn aikavälin aikana.

Tämä lähestymistapa kuvasi hyvin alueiden oleskelun intensiteettiä, mutta ei erottanut yksittäisiä asiakaskäyntejä. Näin yksi asiakas, joka viipyi pitkään yhdellä alueella, saattoi painottaa aluetta analyysissä enemmän kuin useat lyhyet käynnit. Tulokset olivat siis enemmän sidoksissa havaintotiheyteen kuin asiakasmääriin.

#### Siirtyminen käyntiperusteiseen analyysiin

Analyysin tarkentuessa menetelmässä siirryttiin yksittäisten pisteiden laskennasta asiakaskäyntien tunnistamiseen. Uudessa lähestymistavassa samalle alueelle sijoittuvat peräkkäiset paikannuspisteet, joiden välinen aika on alle 10 minuuttia, tulkittiin yhdeksi yhtenäiseksi asiakaskäynniksi. Tämä aikaraja perustuu oletukseen, että pidemmät tauot viittaavat joko alueen vaihtumiseen tai järjestelmäkatkokseen.

Uuden menetelmän myötä analyysi alkoi kuvata entistä paremmin todellista asiakaskäyttäytymistä, kuten kiinnostusta tiettyjä alueita kohtaan. Tästä muodostettiin kaksi keskeistä mittaria:

- Trendaavat alueet: viisi aluetta, joissa asiakkaat viipyvät keskimäärin pisimpään

- Hiipuvat alueet: viisi aluetta, joissa asiakkaat viipyvät keskimäärin lyhyimmän ajan


### Ostoskäyntien määrä


Vuosittaisten ostoskäyntien jakauma eri vähimmäiskestojen perusteella:

- 2019 asiakaskäyntejä **1 minuutin** vähimmäiskestolla **58538**
- 2019 asiakaskäyntejä **2 minuutin** vähimmäiskestolla **38735**
- 2019 asiakaskäyntejä **3 minuutin** vähimmäiskestolla **30503**
- 2019 asiakaskäyntejä **4 minuutin** vähimmäiskestolla **25873**
- 2019 asiakaskäyntejä **5 minuutin** vähimmäiskestolla **22895**
- 2019 asiakaskäyntejä **6 minuutin** vähimmäiskestolla **20781**
- 2019 asiakaskäyntejä **7 minuutin** vähimmäiskestolla **19194**

Ostoskäynnit rajataan laskettavaksi kolmen minuutin vähimmäiskeston ja neljän tunnin enimmäiskeston perusteella:

30 503 käyntiä/vuosi ≈ 84 käyntiä/päivä ≈ 4,0 käyntiä/kärry/päivä (21 ostoskärryä, joiden sensoridata käyttökelpoista)

Tähän dataan perustuen ostoskäyntien määrä kaikkien 31 sensoreilla varustettujen ostoskärryjen osalta on yhteensä arviolta ~45 000 käyntiä/vuosi.

Kyseistä aikaa voidaan yleisesti pitää sopivana vähimmäiskestona ostoskärryillä suoritetulle kauppakäynnille pinta-alaltaan suuressa myymälässä. Se rajaa tuloksista virheellistä dataa, kuten kärryparkissa/latauspisteessä esiintyvää paikannuskohinaa. Neljän tunnin enimmäiskesto rajaa tuloksista niin ikään virheellisiä arvoja, joita voi muodostua esimerkiksi henkilökunnan käyttäessä kärryjä tuotteiden hyllytykseen tai osana muita myymälän toimintoja.

#### Ostoskäyntien laskeminen ja visualisointi

Ostoskäynnit lasketaan python-ohjelmalla **```analyysifunktiot.py```**, joka muodostaa yhteyden tietokantaan, hakee datan tietokannasta, käsittelee sen ja visualisoi erilliseen käyttöliittymään.

#### Yhteyden muodostaminen tietokantaan

Ohjelma luo yhteyden tietokantaan **```tietokantayhteys_moduuli.py```**-moduulitiedoston avulla.

#### Ostoskäynnit ja niiden kestot tunnistetaan SQL-kyselyillä CTE-rakenteita hyödyntäen

Ohjelma suorittaa tietokannassa käyttäjän valitseman vuoden perusteella kolme SQL-kyselyä:

- Kuukausi- ja päiväkohtaisten käyntien haku

    - Käynti määritellään alkavaksi, kun paikannusdatan "Status"-sarake muuttuu koordinaattien perusteella arvosta "latausasema" arvoon "valid", jolloin ostoskärry on siirtynyt kärryparkista myymälän sisäpuolelle

    - Käynti määritellään päättyväksi, kun "Status"-sarake muuttuu arvosta "valid" arvoon "latausasema"

    - Käynnin keston suodatus: vähintään 3 min, enintään 4 h

- Yksittäisten käyntien kestojen laskeminen

#### Datan käsittely

Dataa jatkokäsitellään Pandas-kirjaston avulla.

- Tulokset muunnetaan Pandas-dataframeiksi ja valmistellaan jatkokäsittelyä varten

    - Ryhmittely aikaleimojen perusteella

    - Käyntien suodatus keston mukaan

    - Tilastollisten suureiden laskeminen

- Kauppakäyntien ryhmittely ajanjaksoittain

    - Kuukausi- ja päivätaso

- Päivittäisistä käyntimääristä lasketaan seitsemän päivän liukuva keskiarvo

#### Visualisointi Streamlit-käyttöliittymässä

Data visualisoidaan kuvaajien avulla käyttöliittymässä, joka koostuu seuraavista rakenteista:

- Alasvetovalikko, josta käyttäjä valitsee tarkasteltavan vuoden

- Kuvaajat, jotka visualisoivat valitun vuoden dataa:

    - Kauppakäyntien keston jakauma pylväsdiagrammeina (3-5, 5-10, 10-20 ja >20 min)

    - Keskeiset mittarit kauppakäyntien kestoista (mediaani ja 75. & 95. persentiili)

    - Interaktiivinen kuvaaja, joka esittää kävijämäärän graafina vuositasolta päivätasolle

    - Liukuva seitsemän päivän keskiarvo pidempiaikaisten muutosten selkeämpään havainnointiin


#### Käyntien kesto

Datasta ilmenee, että vuosittaisten (2019) ostoskäyntien keston mediaani on noin 10 minuuttia. 75 % käynneistä on kestoltaan alle 23,6 minuuttia ja 5 % käynneistä on kestoltaan yli tunnin mittaisia (60,5 min).

#### Kävijämäärien kehitys

Datasta käy selkeästi ilmi kävijämäärien sesonkiaikainen nousu (esim. juhannus, joulu) sekä yksittäisiä kävijäpiikkejä (esim. halloween, vuodenvaihde). Myös kampanjoiden aikaansaama kävijämäärien nousu on havaittavissa (esim. Nettopäivät).


## 8. Johtopäätökset ja jatkotoimenpiteet

Muodostamamme analyysi datan laadusta tarjoaa kauppiaalle ja paikannuslaitteiden kehittäjälle käsityksen siitä, millaisia ominaisuuksia tuotetulla datalla on, ja kuinka suuri osuus datasta on käyttökelpoista asiakkaiden käyttäytymisen tarkasteluun. 

Suosittujen alueiden analyysi tarjoaa hyödyllistä tietoa esimerkiksi myymälän tilasuunnitteluun, kampanjapaikkojen sijoitteluun ja asiakasvirtojen ohjaukseen. Tieto eri alueiden suosittuudesta auttaa tunnistamaan sekä myymälän houkuttelevimmat että vähiten kiinnostavat alueet objektiivisen, käyntiperusteisen mittauksen avulla.

Kävijämäärien analyysin perusteella voidaan mitata sesonkiaikojen ja kampanjoiden vaikutusta kävijämääriin ja seurata yleisesti kävijämäärien kehitystä. Mikäli dataa kerättäisiin pidemmällä aikavälillä, analyysiä voisi kehittää edelleen vuositason vertailujen tekemiseen.

Projektissa saadun tiedon perusteella olisi hyödyllistä tarkistaa sensorien toimintaa ja selvittää syy sensorien välisille eroille kerätyn datan määrässä. 

Projektin keskeiseksi puutteeksi jäi ETL-prosessissa havaittu virhe ja suodattimien puutteellisuus. Mahdollinen syy nopeuden suodattamiseen liittyvälle virheelle voi olla ainakin se, ettei koodissa huomioitu mahdollisia samalle aikaleimalle ajoittuvia havaintoja, joiden kohdalla nopeussuodatuksen logiikka on viallinen, sillä se vertaa nimenomaan kahden peräkkäisen havainnon aikaleimaa. Virheen korjaamisen lisäksi suodattimia voisi kehittää edelleen rajaamaan datan kohinaa tarkemmin nopeuden ja sijainnin epärealististen vaihteluiden perusteella. 




