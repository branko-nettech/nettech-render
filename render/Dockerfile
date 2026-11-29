# Oznaka slike mora da odgovara verziji playwright paketa sa kojom je servis razvijan (1.63.0).
# Slika sadrži Python 3.12, paket playwright iste verzije i Chromium.
FROM mcr.microsoft.com/playwright/python:v1.63.0-noble
WORKDIR /app/render
COPY . /app/render
RUN bash fetch_fonts.sh
# CHROME_PATH prazan = koristi ugradjeni Chromium; PIP_BREAK_SYSTEM_PACKAGES jer je Python sistemski (Ubuntu 24.04)
ENV CHROME_PATH="" PORT=8088 PYTHONUNBUFFERED=1 PIP_BREAK_SYSTEM_PACKAGES=1
# Slika ima pregledače i sistemske biblioteke, ali ne i Python paket playwright, pa ga instaliramo iste verzije.
RUN pip install --no-cache-dir playwright==1.63.0 pillow==12.3.0
EXPOSE 8088
CMD ["python", "app.py"]
