# Local integration fixture only. Upstream retired the original image.
FROM golang:1.25-bookworm AS build
WORKDIR /src
RUN git init && git remote add origin https://github.com/minio/minio.git && \
    git fetch --depth 1 origin 0d7408fc9969caf07de6a8c3a84f9fbb10a6739e && git checkout FETCH_HEAD
RUN CGO_ENABLED=0 go build -trimpath -o /minio .
FROM debian:bookworm-slim
COPY --from=build /minio /usr/local/bin/minio
COPY --from=build /src/LICENSE /usr/share/doc/minio/LICENSE
ENTRYPOINT ["minio"]
