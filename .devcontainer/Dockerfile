# Reproducible, unprivileged development tooling. Not the production Hermes host.
FROM mcr.microsoft.com/devcontainers/javascript-node:1-22-bookworm

USER root
RUN apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      python3 python3-venv python3-pip git ca-certificates \
    && rm -rf /var/lib/apt/lists/*
USER node
WORKDIR /workspaces/Nicholas-AI-OS
