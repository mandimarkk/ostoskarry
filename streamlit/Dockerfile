# Peruskuvan määrittely (voit käyttää samaa tai uudempaa Python-versiota)
FROM python:3.12-slim

# Määritellään työskentelyhakemisto kontille (sama kuin ETL:ssä on hyvä)
WORKDIR /app

# Kopioidaan requirements.txt ensin. Tämä on tehokasta Dockerin välimuistin kannalta:
# Jos requirements.txt ei muutu, tätä ja seuraavaa RUN-kerrosta ei rakenneta uudelleen turhaan.
COPY requirements.txt ./

# Asentaa riippuvuudet streamlit/requirements.txt -tiedostosta
RUN pip install --no-cache-dir -r requirements.txt

# Kopioidaan kaikki muu tämän kansion sisältö konttiin (/app-kansioon)
# Tämä kopioi app.py:n ja esim. kauppa.jpg:n, jos se on tässä samassa streamlit-kansiossa.
COPY . .

# --- Streamlit-kohtaiset lisäykset ---

# Kerrotaan Dockerille, että kontti paljastaa portin 8501 (Streamlitin oletus)
# Tämä mahdollistaa yhteyden ottamisen konttiin selaimella.
EXPOSE 8501

# Määritetään ympäristömuuttujat Streamlit-palvelimelle
# Nämä varmistavat, että Streamlit kuuntelee liikennettä oikein kontin sisällä.
ENV PYTHONUNBUFFERED=1
ENV PYTHONIOENCODING=utf-8
ENV STREAMLIT_SERVER_PORT=8501
ENV STREAMLIT_SERVER_ADDRESS=0.0.0.0
ENV STREAMLIT_SERVER_ENABLE_CORS=false
ENV STREAMLIT_SERVER_HEADLESS=true
ENV STREAMLIT_BROWSER_GATHER_USAGE_STATS=false

# Ajetaan Streamlit-sovellus, kun kontti käynnistyy.
# Korvataan nimi oikein, eli dashboard.py.
CMD ["streamlit", "run", "dashboard.py", "--server.port=8501", "--server.address=0.0.0.0"]

