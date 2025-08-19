FROM python:3.11-slim

RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    make \
    git \
    pkg-config \
    flex \
    bison \
    protobuf-compiler \
    libprotobuf-dev \
    libnl-3-dev \
    libnl-route-3-dev \
    libcap-dev \
    && rm -rf /var/lib/apt/lists/*

RUN git clone https://github.com/google/nsjail.git /tmp/nsjail \
    && cd /tmp/nsjail \
    && make \
    && mv /tmp/nsjail/nsjail /usr/local/bin/ \
    && rm -rf /tmp/nsjail

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

RUN pip install --no-cache-dir \
    pandas \
    numpy \
    requests \
    python-dateutil

COPY app.py .
COPY nsjail.cfg .

RUN useradd -m -u 1001 appuser

RUN chmod 755 /app

EXPOSE 8080

USER appuser

CMD ["python", "app.py"]