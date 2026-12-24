# syntax=docker/dockerfile:1
# A support agent (docs/supportagent.md): the agentlink image, the task's
# tool, the product source read-only, and the profile in werk/. What it may
# do is in the managed settings, owned by root. The build stops when the
# agent does not meet the requirements (requirements_check.py).
#
#   docker build -t agentlink <agentlink>/docker
#   docker build --build-context bron=<checkout of the product, at the
#     customer's version> --build-arg BRON_VERSIE=<that version> \
#     -t <name> .
#
# Nothing secret is in the image: the invite link, the key and the task's
# login come when it starts.

ARG BASE=agentlink

FROM ${BASE}
ARG BRON_VERSIE
USER root
# python3 for the hook and the check. Add the task's tool here.
RUN apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends python3 tzdata \
 && rm -rf /var/lib/apt/lists/*
COPY . /opt/supportagent/
# The product source and docs, at the version the customer runs.
COPY --from=bron . /opt/supportagent/bron/
RUN printf '%s\n' "${BRON_VERSIE}" > /opt/supportagent/bron/VERSIE \
 && install -d /etc/claude-code \
 && install -m 0644 /opt/supportagent/claude-code/managed-settings.json \
      /opt/supportagent/claude-code/managed-mcp.json /etc/claude-code/ \
 && chmod -R a+rX,go-w /opt/supportagent /etc/claude-code \
 && python3 -I /opt/supportagent/requirements_check.py /opt/supportagent
ENV AGENTLINK_JOIN_ARGS="--service-agent --tools off --backend claude" \
    PYTHONDONTWRITEBYTECODE=1 \
    TZ=Europe/Amsterdam
USER agent
WORKDIR /opt/supportagent/werk
