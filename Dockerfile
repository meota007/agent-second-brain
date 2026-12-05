FROM python:3.12-slim-bookworm

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin

RUN apt-get update \
 && apt-get install -y --no-install-recommends git curl ca-certificates gnupg procps ripgrep \
 && rm -rf /var/lib/apt/lists/*

RUN curl -fsSL https://deb.nodesource.com/setup_22.x | bash - \
 && apt-get install -y --no-install-recommends nodejs \
 && rm -rf /var/lib/apt/lists/*

RUN npm install -g opencode-ai \
 && npm cache clean --force

RUN pip install --no-cache-dir uv

RUN useradd --create-home --shell /bin/bash app

WORKDIR /app

COPY . /app

RUN mkdir -p /app/vault /home/app/.config/opencode /home/app/.local/share/opencode /home/app/.dbrain \
 && chmod +x /app/deploy/opencode-entrypoint.sh \
 && chown -R app:app /app /home/app/.config /home/app/.local /home/app/.dbrain

USER app

RUN uv sync --frozen --no-dev

ENTRYPOINT ["/app/deploy/opencode-entrypoint.sh"]
