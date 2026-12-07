FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive \
    PGPLOT_DIR=/usr/lib/pgplot5/ \
    LD_LIBRARY_PATH=/usr/lib/x86_64-linux-gnu:/usr/lib/pgplot5 \
    BRATS_BUILD_ROOT=/opt/brats-cache \
    PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential gfortran git make \
    funtools libfuntools-dev libreadline-dev libgsl-dev libpng-dev \
    libx11-dev libxaw7-dev libxt-dev libxmu-dev pgplot5 \
    python3 python3-pip python3-venv python3-full \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
RUN python3 -m venv /opt/venv
ENV PATH="/opt/venv/bin:${PATH}"
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN python -c "from brats_backend.runner import ensure_brats; print('Built:', ensure_brats())"
RUN useradd --create-home --uid 10001 appuser \
    && mkdir -p /opt/brats-cache \
    && chown -R appuser:appuser /app /opt/brats-cache
USER appuser

EXPOSE 8501
HEALTHCHECK --interval=30s --timeout=5s --start-period=90s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8501/_stcore/health', timeout=3)" || exit 1
CMD ["python", "-m", "streamlit", "run", "app.py", "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true"]
