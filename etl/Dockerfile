# Peruskuvan määrittely
FROM python:3.10-slim

# Määritellään työskentelyhakemisto kontille
WORKDIR /app

# Kopioidaan requirements.txt
COPY requirements.txt ./

# Asentaa riippuvuudet
RUN pip install --no-cache-dir -r requirements.txt

# Kopioidaan koko projektikoodi
COPY . .

# Ajetaan etl.py, kun kontti käynnistyy
CMD ["python", "-u", "etl.py"]