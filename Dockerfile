FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN useradd --system --uid 10001 --create-home bot

COPY requirements.txt requirements-hss.txt /app/
ARG INSTALL_HSS=false
RUN python -m pip install --upgrade pip \
    && python -m pip install -r /app/requirements.txt \
    && if [ "$INSTALL_HSS" = "true" ]; then \
         apt-get update \
         && apt-get install -y --no-install-recommends git \
         && python -m pip install -r /app/requirements-hss.txt \
         && apt-get purge -y --auto-remove git \
         && rm -rf /var/lib/apt/lists/*; \
       fi

COPY --chown=bot:bot . /app/
RUN mkdir -p /app/data /app/logs && chown -R bot:bot /app

USER bot

CMD ["python", "main.py"]
