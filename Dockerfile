FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential pkg-config zlib1g-dev libjpeg62-turbo-dev libfreetype6-dev \
    liblcms2-dev libopenjp2-7-dev libtiff-dev libwebp-dev libharfbuzz-dev \
    libfribidi-dev libxcb1-dev \
    && rm -rf /var/lib/apt/lists/*
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8501
HEALTHCHECK CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:%s/_stcore/health' % os.getenv('PORT', '8501'))"
CMD ["sh", "-c", "streamlit run app.py --server.address=0.0.0.0 --server.port=${PORT:-8501} --server.headless=true"]
