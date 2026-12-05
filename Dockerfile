# The demo does not re-implement the router: it installs the published router
# package at a pinned commit and drives its real classifier, catalog and policy.
FROM python:3.12-slim

ARG ROUTER_REPO=https://github.com/fstandhartinger/auto-model-router.git
ARG ROUTER_REF=61c0262acbb2248843c0fb67e2f51659d4e6cd60

RUN apt-get update \
 && apt-get install -y --no-install-recommends git ca-certificates curl \
 && rm -rf /var/lib/apt/lists/*

# curl stays in the image on purpose: the platform's container health check
# execs it inside the container, and a slim image has neither curl nor wget.

WORKDIR /srv

COPY app/retired_aa.py /tmp/retired_aa.py
RUN git clone --filter=blob:none --no-checkout "$ROUTER_REPO" /tmp/router \
 && git -C /tmp/router checkout --quiet "$ROUTER_REF" \
 && cp -r /tmp/router/auto_router /srv/auto_router \
 && python /tmp/retired_aa.py /srv/auto_router/data/bench-snapshot.json \
 && echo "$ROUTER_REF" > /srv/ROUTER_REF \
 && rm -rf /tmp/router /tmp/retired_aa.py

COPY requirements.txt /srv/requirements.txt
RUN pip install --no-cache-dir -r /srv/requirements.txt

# The routing classifier is baked into the image, so a restart never downloads it and the
# running container needs no outbound access to Hugging Face. The revision is pinned in the
# router package and verify_files() refuses any file that does not match its pinned SHA-256.
ENV HF_HOME=/srv/hf HF_HUB_DISABLE_XET=1
RUN python -c "from huggingface_hub import snapshot_download; from auto_router import s1_router as s; \
p = snapshot_download(s.REPO, revision=s.REVISION, allow_patterns=[s.MODEL_FILE, 'meta.json', 'tokenizer/*']); \
s.verify_files(p); print('s1-llm-auto-router verified', s.REVISION)"
ENV HF_HUB_OFFLINE=1

COPY app /srv/app
COPY static /srv/static
# Structured JSON logs + request ids (logging standard, AGENTS.md; logkit/README.md). No IPs or user agents.
COPY logkit/logkit.py logkit/logkit_asgi.py /srv/

ENV PORT=8080 \
    PYTHONUNBUFFERED=1 \
    AUTO_ROUTER_CACHE_DIR=/tmp/bench-cache \
    LOG_APP=whichmodel LOG_IP=0 LOG_UA=0 LOG_ASGI_TARGET=app.main:app

EXPOSE 8080
CMD ["sh", "-c", "uvicorn logkit_asgi:app --host 0.0.0.0 --port ${PORT} --no-access-log"]
