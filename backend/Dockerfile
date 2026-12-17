FROM python:3.11-slim-bookworm@sha256:ef56ae98435cc40d8a27020b0b32a9941515acd5840f0fba34858bb34dd362d1 as builder

WORKDIR /build

RUN apt-get update \
    && apt-get upgrade -y \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --prefix=/install -r requirements.txt

FROM python:3.11-slim-bookworm@sha256:ef56ae98435cc40d8a27020b0b32a9941515acd5840f0fba34858bb34dd362d1 as runner

WORKDIR /app

RUN groupadd -g 10001 appgroup && \
    useradd -r -u 10001 -g appgroup -s /sbin/nologin -M appuser

COPY --from=builder --chown=appuser:appgroup /install /usr/local

COPY --chown=appuser:appgroup /app ./app/

COPY --chown=appuser:appgroup central_lambda/ ./central_lambda/

ENV PYTHONUNBUFFERED=1 \
    PYTHONWRITEBYTECODE=1

USER appuser

ENTRYPOINT ["python", "-m", "awslambdaric"]

CMD ["central_lambda.handler.lambda_handler"]