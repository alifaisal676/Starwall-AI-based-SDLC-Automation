# OpenCode coding agent in a container (M5 test, Track A). It talks only to the local DeepSeek adapter.
FROM node:22-slim
ARG OPENCODE_PKG=@opencode/cli@2.6.7
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates && rm -rf /var/lib/apt/lists/* \
 && npm install -g "$OPENCODE_PKG" && npm cache clean --force
USER node
RUN git config --global user.name "AI agent (test)" && git config --global user.email "ai-agent@example.invalid" \
 && git config --global --add safe.directory '*'
WORKDIR /work
