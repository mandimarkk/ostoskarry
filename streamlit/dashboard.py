"""
Data-analyysiportaali Streamlit-sovellus.


Moduuli tarjoaa interaktiivisen dashboardin ostoskärryjen sensoridatan analysointiin. Sisältäen kolme päänäkymää:

Päänäkymät:
    - **Datan laatu**: luottettavat vs epäolennainen data per kärry
    - **Suositut alueet**: top/bottom viipymäajat kaupan eri alueilla 
    - **Kävijämäärät**: ostoskäyntien määrät ja kestojakaumat 

    
Dependencies:
    - Tietokantayhteys_moduuli.muodosta_engine 
    - Analyysifunktiot.laske_kayntikerrat_kuukausittain_sql, laske_kayntikerrat_kuukausittain_sql, hae_paivataso_visits, hae_sessio_durations, load_data_quality_by_node, hae_kayntiaikaleimat, get_litshit_by_time, piirra_yhdistetty_litshit, get_distinct_years
"""

import sys
sys.path.append('codes') # Lisää codes-hakemiston moduulipolkuun
sys.path.append('photos') # Lisää kuvat-hakemiston moduulipolkuun

import streamlit as st
import pandas as pd
import matplotlib.pyplot
import matplotlib.ticker as ticker
import plotly.express as px
import threading
import os
from sqlalchemy import create_engine, text

from tietokantayhteys_moduuli import muodosta_engine
from analyysifunktiot import laske_kayntikerrat_kuukausittain_sql, hae_paivataso_visits, hae_sessio_durations, load_data_quality_by_node, hae_kayntiaikaleimat, get_litshit_by_time, piirra_yhdistetty_litshit, get_distinct_years


# --- Sovelluskonfiguraatio ---
st.set_page_config(page_title="Data-analyysi", layout="wide")
st.title("📈 Ostoskärrydatan analyysiportaali")

# --- Sivunavigointi ---
st.sidebar.title("🔍 Valitse näkymä")
valittu_nakyma = st.sidebar.radio("Sivut", [
    "Datan laatu",
    "Suositut alueet",
    "Kävijämäärät"
])

# --- Tietokantayhteys ---
engine = muodosta_engine()

# --- Tekstiresurssit ---
TEXTS = {
    "titles": {
        "main": "Kärryraportti koko datasta per kärry (node_id)",
        "summary": "Datan laadun kokonaisjakauma",
        "valid_vs_outlier": "Luotettava vs. Epäolennainen -osuudet per kärry",
        "valid_vs_outlier_summary": "Luotettava vs. Epäolennainen -yhteenveto",
        "bar_chart": "Datan laatuluokat koko aineistossa",
        "donut_chart": "Luotettava vs Epäolennainen -osuudet koko datamäärästä"
    },
    "spinner": "Haetaan data…",
    "metrics": {
        "valid": "Luotettavat-havainnot yhteensä",
        "outlier": "Epäolennaiset-havainnot yhteensä",
        "latausasema": "Latausasema-havainnot yhteensä",
        "irrelevant": "Merkityksettömät-havainnot yhteensä"
    },
    "columns": {
        "node_id": "Ostoskärry",
        "valid": "Luotettava",
        "outlier": "Epäolennainen",
        "latausasema": "Latausasema",
        "irrelevant": "Merkityksetön",
        "total": "Yhteensä",
        "valid_%": "Luotettava %",
        "outlier_%": "Epäolennainen %",
        "latausasema_%": "Latausasema %",
        "irrelevant_%": "Merkityksetön %"
    }
}

def cached_litshit(vuosi, kuukausi, path="codes/dwell_time_summary.csv"):
    """
    Tämä funktio lataa ja suorittaa kaupan alueiden viipymäaikatiedot CSV-tiedostosta.

    
    Parametrit:
        vuosi: Analysoitava vuosi (esim. 2019)


        kuukausi: Analysoitava kuukausi (1-12) 


        path: CSV-tiedoston polku, jossa viipymäaikatiedot.

    Palauttaa:
        df_combined: Yhdistetty Dataframe, jossa

            - Sarake "Alue" sisältää alueiden nimet 
            - Sarake "Viipymäaika (min)" viipymäajan minuutteina 
            - Sarake "type" kertoo onko rivi TOP5  vai BOT5
        
        Palautta tyhjän DataFramen, jos tiedostoa ei löydy tai dataa ei ole. 
    """
    try:
        df = pd.read_csv(path)
        # Suodata valittu vuosi & kuukausi
        df = df[(df["vuosi"] == vuosi) & (df["kuukausi"] == kuukausi)]
        if df.empty:
            return pd.DataFrame()
        
        # Poista “Kassat”-alue, koska se ei ole relevantti analyysissä   
        df = df[df["zone"] != "Kassat"]

        # Valitse top5 ja bottom5 viipymäajan mukaan
        lit5 = df.nlargest(5, "total_minutes").copy()
        lit5["type"] = "LIT5"
        shit5 = df.nsmallest(5, "total_minutes").copy()
        shit5["type"] = "SHIT5"

        # Yhdistä ja ja nimeä sarakkeet selkokielisiksi 
        df_combined = pd.concat([lit5, shit5], ignore_index=True)
        df_combined.rename(columns={
            "zone": "Alue",
            "total_minutes": "Viipymäaika (min)"
        }, inplace=True)
        return df_combined
    
    except FileNotFoundError:
        st.error(f"Tiedostoa ei löytynyt: {path}")
        return pd.DataFrame()


if valittu_nakyma == "Datan laatu":
    # Näytä datan laatunäkymä
    st.title(TEXTS["titles"]["main"])
    df_quality = load_data_quality_by_node(engine)

    # Luo pivot-taulukko tilastojen laskemista varten
    pivot_full_df = df_quality.pivot(index='node_id', columns='status', values='count').fillna(0)
    pivot_full_df['total'] = pivot_full_df.sum(axis=1)

    # Laske prosenttiosuudet
    pivot_full_df['valid_%'] = 100 * pivot_full_df.get('valid', 0) / pivot_full_df['total']
    pivot_full_df['outlier_%'] = 100 * pivot_full_df.get('outlier', 0) / pivot_full_df['total']
    pivot_full_df['latausasema_%'] = 100 * pivot_full_df.get('latausasema', 0) / pivot_full_df['total']
    pivot_full_df['irrelevant_%'] = 100 * pivot_full_df.get('irrelevant', 0) / pivot_full_df['total']

    # Muotoile ja näytä taulukko
    ordered_columns = [
        "valid", "outlier", "latausasema", "irrelevant", "total",
        "valid_%", "outlier_%", "latausasema_%", "irrelevant_%"
    ]
    pivot_full_df = pivot_full_df[ordered_columns]
    pivot_full_df.rename(columns=TEXTS["columns"], inplace=True)
    pivot_full_df.rename_axis(TEXTS["columns"]["node_id"], inplace=True)

    st.dataframe(
        pivot_full_df.style.format({
            TEXTS["columns"]["valid"]: "{:.0f}",
            TEXTS["columns"]["outlier"]: "{:.0f}",
            TEXTS["columns"]["latausasema"]: "{:.0f}",
            TEXTS["columns"]["irrelevant"]: "{:.0f}",
            TEXTS["columns"]["total"]: "{:.0f}",
            TEXTS["columns"]["valid_%"]: "{:.1f}%",
            TEXTS["columns"]["outlier_%"]: "{:.1f}%",
            TEXTS["columns"]["latausasema_%"]: "{:.1f}%",
            TEXTS["columns"]["irrelevant_%"]: "{:.1f}%"
        }),
        use_container_width=True
    )

    # Yhteenveto-metrikit
    st.header(TEXTS["titles"]["summary"])
    total_valid = int(pivot_full_df[TEXTS["columns"]["valid"]].sum())
    total_outlier = int(pivot_full_df[TEXTS["columns"]["outlier"]].sum())
    total_latausasema = int(pivot_full_df[TEXTS["columns"]["latausasema"]].sum())
    total_irrelevant = int(pivot_full_df[TEXTS["columns"]["irrelevant"]].sum())

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric(TEXTS["metrics"]["valid"], str(total_valid))
    with col2:
        st.metric(TEXTS["metrics"]["outlier"], str(total_outlier))
    with col3:
        st.metric(TEXTS["metrics"]["latausasema"], str(total_latausasema))
    with col4:
        st.metric(TEXTS["metrics"]["irrelevant"], str(total_irrelevant))

    # Visualisointi
    donitsi_df = pd.DataFrame({
        "Tyyppi": [
            TEXTS["columns"]["valid"],
            TEXTS["columns"]["outlier"],
            TEXTS["columns"]["latausasema"],
            TEXTS["columns"]["irrelevant"]
        ],
        "Määrä": [total_valid, total_outlier, total_latausasema, total_irrelevant]
    })

    fig_barh = px.bar(
        donitsi_df,
        x="Määrä",
        y="Tyyppi",
        orientation='h',
        color="Tyyppi",
        title=TEXTS["titles"]["bar_chart"],
        color_discrete_map={
            TEXTS["columns"]["valid"]: "#5BC0BE",
            TEXTS["columns"]["outlier"]: "#FC5A5A",
            TEXTS["columns"]["latausasema"]: "#89CFF0",
            TEXTS["columns"]["irrelevant"]: "#D3D3D3"
        },
        text="Määrä"
    )
    fig_barh.update_traces(textposition='outside')
    st.plotly_chart(fig_barh, use_container_width=True)

    st.header(TEXTS["titles"]["valid_vs_outlier"])
    pivot_valid_df = df_quality.pivot(index='node_id', columns='status', values='count').fillna(0)
    pivot_valid_df['total'] = pivot_valid_df.get('valid', 0) + pivot_valid_df.get('outlier', 0)
    pivot_valid_df['valid_%'] = 100 * pivot_valid_df.get('valid', 0) / pivot_valid_df['total']
    pivot_valid_df['outlier_%'] = 100 * pivot_valid_df.get('outlier', 0) / pivot_valid_df['total']

    valid_cols = ["valid", "valid_%", "outlier", "outlier_%"]
    pivot_valid_df = pivot_valid_df[valid_cols]
    pivot_valid_df.rename(columns=TEXTS["columns"], inplace=True)
    pivot_valid_df.rename_axis(TEXTS["columns"]["node_id"], inplace=True)

    st.dataframe(
        pivot_valid_df.style.format({
            TEXTS["columns"]["valid"]: "{:.0f}",
            TEXTS["columns"]["valid_%"]: "{:.1f}%",
            TEXTS["columns"]["outlier"]: "{:.0f}",
            TEXTS["columns"]["outlier_%"]: "{:.1f}%"
        }),
        use_container_width=True
    )

    st.header(TEXTS["titles"]["valid_vs_outlier_summary"])
    total_valid = int(pivot_valid_df[TEXTS["columns"]["valid"]].sum())
    total_outlier = int(pivot_valid_df[TEXTS["columns"]["outlier"]].sum())

    col1, col2 = st.columns(2)
    with col1:
        st.metric(TEXTS["metrics"]["valid"], str(total_valid))
    with col2:
        st.metric(TEXTS["metrics"]["outlier"], str(total_outlier))


    donitsi_df = pd.DataFrame({
        "Tyyppi": [TEXTS["columns"]["valid"], TEXTS["columns"]["outlier"]],
        "Määrä": [total_valid, total_outlier]
    })

    fig_donut = px.pie(
        donitsi_df,
        names="Tyyppi",
        values="Määrä",
        hole=0.5,
        title=TEXTS["titles"]["donut_chart"],
        color="Tyyppi",
        color_discrete_map={
            TEXTS["columns"]["valid"]: "lightblue",
            TEXTS["columns"]["outlier"]: "lightcoral"
        }
    )
    fig_donut.update_traces(textposition='outside', textinfo='label+percent')
    st.plotly_chart(fig_donut, use_container_width=True)

if valittu_nakyma == "Suositut alueet":
    # Näytä suositut alueet -näkymä
    st.header("Suositut alueet")

    vaihtoehto = st.radio("Valitse analyysin tyyppi", ["Yksi kuukausi", "Kaksi kuukautta"])
    vuodet = get_distinct_years(engine)

    KUUKAUDET = {
    "Tammikuu": 1,
    "Helmikuu": 2,
    "Maaliskuu": 3,
    "Huhtikuu": 4,
    "Toukokuu": 5,
    "Kesäkuu": 6,
    "Heinäkuu": 7,
    "Elokuu": 8,
    "Syyskuu": 9,
    "Lokakuu": 10,
    "Marraskuu": 11,
    "Joulukuu": 12
    
    }

    SARAKENIMET = {
    "zone": "Alue",
    "total_minutes": "Viipymäaika (min)"
    }

    if vaihtoehto == "Yksi kuukausi":
        # Yhden kuukauden analyysi
        vuosi = st.selectbox("Valitse vuosi", vuodet, key="yk_vuosi")
        kuukausi_nimi = st.selectbox("Valitse kuukausi", list(KUUKAUDET.keys()), key="yk_kuukausi")
        kuukausi = KUUKAUDET[kuukausi_nimi]
        st.caption(f"Analysoidaan: {kuukausi_nimi} {vuosi}")
        df_zones = cached_litshit(vuosi, kuukausi)

        if not df_zones.empty:
            st.subheader("Kaupan pohjakartta määriteltyjen alueiden kanssa")
            st.image("photos/zonet_kartta.png", use_container_width=True)

            lit = df_zones[df_zones["type"] == "LIT5"]
            shit = df_zones[df_zones["type"] == "SHIT5"]

            st.subheader("Trendaavat alueet:")
            st.dataframe(
                lit.rename(columns=SARAKENIMET)[["Alue", "Viipymäaika (min)"]].sort_values("Viipymäaika (min)", ascending=False),
                use_container_width=True,
                hide_index=True
            )

            st.subheader("Hiipuvat alueet:")
            st.dataframe(
                shit.rename(columns=SARAKENIMET)[["Alue", "Viipymäaika (min)"]].sort_values("Viipymäaika (min)"),
                use_container_width=True,
                hide_index=True
            )
        else:
            st.warning("Ei löytynyt dataa valitulta kuukaudelta.")

    elif vaihtoehto == "Kaksi kuukautta":
        # Kaksi kuukautta -vertailu
        vuosi1 = st.selectbox("Valitse vuosi 1", vuodet, key="vk_vuosi1")
        kk1_nimi = st.selectbox("Valitse kuukausi 1", list(KUUKAUDET.keys()), key="vk_kk1")
        kuukausi1 = KUUKAUDET[kk1_nimi]

        vuosi2 = st.selectbox("Valitse vuosi 2", vuodet, key="vk_vuosi2")
        kk2_nimi = st.selectbox("Valitse kuukausi 2", list(KUUKAUDET.keys()), key="vk_kk2")
        kuukausi2 = KUUKAUDET[kk2_nimi]

        df1 = cached_litshit(vuosi1, kuukausi1)
        df2 = cached_litshit(vuosi2, kuukausi2)

        if not df1.empty and not df2.empty:
            st.subheader("Kaupan pohjakartta määriteltyjen alueiden kanssa")
            st.image("photos/zonet_kartta.png", use_container_width=True)

            st.subheader(f"Trendaavat alueet ({kk1_nimi} {vuosi1})")
            st.dataframe(
                df1[df1["type"] == "LIT5"].rename(columns=SARAKENIMET)[["Alue", "Viipymäaika (min)"]].sort_values("Viipymäaika (min)", ascending=False),
                use_container_width=True,
                hide_index=True
            )
            st.subheader(f"Hiipuvat alueet ({kk1_nimi} {vuosi1})")
            st.dataframe(
                df1[df1["type"] == "SHIT5"].rename(columns=SARAKENIMET)[["Alue", "Viipymäaika (min)"]].sort_values("Viipymäaika (min)"),
                use_container_width=True,
                hide_index=True
            )

            st.subheader(f"Trendaavat alueet ({kk2_nimi} {vuosi2})")
            st.dataframe(
                df2[df2["type"] == "LIT5"].rename(columns=SARAKENIMET)[["Alue", "Viipymäaika (min)"]].sort_values("Viipymäaika (min)", ascending=False),
                use_container_width=True,
                hide_index=True
            )

            st.subheader(f"Hiipuvat alueet ({kk2_nimi} {vuosi2})")
            st.dataframe(
                df2[df2["type"] == "SHIT5"].rename(columns=SARAKENIMET)[["Alue", "Viipymäaika (min)"]].sort_values("Viipymäaika (min)"),
                use_container_width=True,
                hide_index=True
            )
        else:
            st.warning("Ei löytynyt dataa valituilta kuukausilta.")

elif valittu_nakyma == "Kävijämäärät":
    # Näytä kävijämäärät ja ostoskäyntien kestot
    st.title("Asiakasmäärät ja ostoskäyntien kestot")
    
    vuosi = st.selectbox("Valitse vuosi", [2019, 2020])

    with st.spinner("Haetaan data…"):
        kuukausidata = laske_kayntikerrat_kuukausittain_sql(engine, vuosi)
        df_daily = hae_paivataso_visits(engine, vuosi)
        df_sessions = hae_sessio_durations(engine, vuosi)

    # Istuntojen kestojakauma
    st.subheader("Käyntimäärien kestojakauma (≥ 3 min)")

    bins     = [3, 5, 10, 20, df_sessions['duration_min'].max()]
    labels   = ["3–5 min", "5–10 min", "10–20 min", "> 20 min"]
    df_sessions['bin'] = pd.cut(df_sessions['duration_min'],
                                bins=bins, labels=labels, right=False)
    hist = df_sessions['bin'].value_counts().sort_index()
    st.bar_chart(hist)

    # Persentiilit
    median = df_sessions['duration_min'].median()
    p75    = df_sessions['duration_min'].quantile(0.75)
    p95    = df_sessions['duration_min'].quantile(0.95)
    col1, col2, col3 = st.columns(3)
    col1.metric("Mediaani (min)", f"{median:.1f}")
    col2.metric("75 % yli (min)", f"{p75:.1f}")
    col3.metric("95 % yli (min)", f"{p95:.1f}")

    # Päivätason trendi liukuvalla keskiarvolla
    st.subheader("Päivätason trendi")
    df_daily['ma7'] = df_daily['visits'].rolling(window=7, min_periods=1).mean()
    df_daily = df_daily.set_index('date')[['visits','ma7']]
    st.line_chart(df_daily)