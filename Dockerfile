
FROM ubuntu:24.04

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    bash fortune-mod fortunes-min cowsay netcat-openbsd && \
    rm -rf /var/lib/apt/lists/*

ENV PATH="/usr/games:${PATH}"

RUN useradd --system --no-create-home wisecow

WORKDIR /app

COPY wisecow.sh /app/wisecow.sh

RUN chown wisecow:wisecow /app

USER wisecow

EXPOSE 4499

CMD ["bash", "/app/wisecow.sh"]
