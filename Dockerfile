FROM python:3.13-slim@sha256:ffb752e139c0a19692a43af8d8523b274222dd68eebad5d583b45c2201c6e30a AS builder

WORKDIR /build
COPY pyproject.toml ./
COPY requirements.lock ./
COPY src ./src
RUN python -m pip install --no-cache-dir --prefix=/install -r requirements.lock \
    && python -m pip install --no-cache-dir --prefix=/install --no-deps .

FROM python:3.13-slim@sha256:ffb752e139c0a19692a43af8d8523b274222dd68eebad5d583b45c2201c6e30a

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

RUN useradd --create-home --uid 1000 --shell /usr/sbin/nologin bot
COPY --from=builder /install /usr/local

USER bot
ENTRYPOINT ["dragonwilds-bot"]
