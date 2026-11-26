#!/bin/sh
set -e
for u in coordinador semantico diseno; do
  prosodyctl register "$u" localhost "$XMPP_PASSWORD" || true
done
exec runuser -u prosody -- prosody -F