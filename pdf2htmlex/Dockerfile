# pdf2htmlEX conversion sidecar: same converter the annotator used via
# `docker run`, exposed as a small internal HTTP service so the web container
# no longer needs the Docker socket. Not published on any host port.
FROM pdf2htmlex/pdf2htmlex:0.18.8.rc2-master-20200820-ubuntu-20.04-x86_64

RUN apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends python3 \
    && rm -rf /var/lib/apt/lists/*

COPY server.py /srv/server.py

EXPOSE 8080
ENTRYPOINT ["python3", "/srv/server.py"]
