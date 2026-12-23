# The site's container: static-web-server plus the built site, and nothing else.
#
# The image does not build Hugo. CI builds the site and runs scripts/check_build.py on
# that exact output first, then copies it in here, so the files served are the files that
# were checked. Build it the same way locally:
#
#     mise exec -- hugo --gc --minify && python scripts/check_build.py public
#     docker build -t site . && docker run --rm -p 8080:8080 site
#     python scripts/smoke.py http://127.0.0.1:8080
#
# The base image is static-web-server's own, built FROM scratch: one static binary, no
# shell, no package manager. Pinned by digest, so a re-pushed tag cannot change what is
# deployed; Dependabot proposes digest updates.
#
# Why a beta: 2.x never closes idle or stalled connections, so any client can hold file
# descriptors until the server stops accepting connections (GHSA-2fch-9x9r-mxmv, High).
# 3.0.0-beta.2 was the first release to fix it. Checked 2026-12-23: the advisory lists only
# 3.0.0-beta.2 as patched, and stable 2.44.4 (2026-12-15) still has no idle-timeout setting.
# The pin is the newest 3.0.0 beta that was at least 7 days old when it was chosen. Move to
# 3.0.0 stable when it ships.
FROM ghcr.io/static-web-server/static-web-server:3.0.0-beta.5@sha256:d20935c5cb90f2bb9b9f0e0d76b75ce2bdbad2bf89b3910df0a4e94e1453399e

COPY server/sws.toml /etc/sws.toml
COPY public/ /public/

ENV SERVER_CONFIG_FILE=/etc/sws.toml

# The base image runs as root. Nothing here needs it: the server only reads files and
# listens on 8080, an unprivileged port.
USER 65534:65534

EXPOSE 8080
