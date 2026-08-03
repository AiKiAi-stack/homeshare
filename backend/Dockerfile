FROM alpine:3.20

ARG PB_VERSION=0.39.10
ARG PB_SHA256=67f68c8041dbb6a35fd7af5997ffc5063a7a7b96bf9df810360788f9e9975408

RUN apk add --no-cache ca-certificates unzip curl \
    && curl -fsSL -o /tmp/pb.zip https://github.com/pocketbase/pocketbase/releases/download/v${PB_VERSION}/pocketbase_${PB_VERSION}_linux_amd64.zip \
    && echo "${PB_SHA256}  /tmp/pb.zip" | sha256sum -c - \
    && unzip -q /tmp/pb.zip -d /pb \
    && chmod +x /pb/pocketbase \
    && rm /tmp/pb.zip \
    && apk del unzip curl \
    && adduser -D -H -u 1000 pocketbase

WORKDIR /pb

COPY --chown=pocketbase:pocketbase pb_migrations /pb/pb_migrations
COPY --chown=pocketbase:pocketbase pb_public /pb/pb_public
COPY --chown=pocketbase:pocketbase pb_hooks /pb/pb_hooks
COPY --chown=pocketbase:pocketbase docker-entrypoint.sh /pb/docker-entrypoint.sh

RUN chmod +x /pb/docker-entrypoint.sh \
    && mkdir -p /pb/pb_data /pb/pb_hooks \
    && chown -R pocketbase:pocketbase /pb

USER pocketbase

EXPOSE 8080

ENTRYPOINT ["/pb/docker-entrypoint.sh"]
