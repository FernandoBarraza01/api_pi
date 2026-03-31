# Dockerfile

FROM python:3.13-bookworm

# 1. Instalar dependencias del sistema operativo (GeoDjango)
RUN apt-get update && \
    echo "deb http://deb.debian.org/debian bookworm main contrib non-free" > /etc/apt/sources.list && \
    echo "deb http://deb.debian.org/debian bookworm-updates main contrib non-free" >> /etc/apt/sources.list && \
    echo "deb http://deb.debian.org/debian-security bookworm-security main contrib non-free" >> /etc/apt/sources.list && \
    apt-get update && \
    apt-get install -y --no-install-recommends \
        postgresql-client \
        binutils \
        libproj-dev \
        gdal-bin \
        libgdal-dev && \
    rm -rf /var/lib/apt/lists/*

# 2. Configuración del proyecto
WORKDIR /api_pi
COPY requirements.txt /api_pi/
RUN pip install --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# 3. Copia el resto del código
COPY . /api_pi/

# 4. Comando por defecto (CMD)
# Ya NO ejecutamos 'makemigrations'. Solo 'migrate' y 'runserver'.
CMD ["bash", "-c", "chmod +x wait-for-db.sh && ./wait-for-db.sh && python manage.py migrate --noinput && python manage.py runserver 0.0.0.0:8000"]