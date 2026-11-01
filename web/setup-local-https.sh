#!/usr/bin/env bash
# Command. Create a reusable local CA and a server certificate for one LAN host.
# Args: LAN IP or hostname. Example: bash web/setup-local-https.sh 192.168.1.100
# Returns: generated file paths and launch instructions; never installs trust.
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
if [[ $# != 1 || -z "$1" || "$1" == *[!a-zA-Z0-9.:-]* ]]; then
    printf 'Usage: bash web/setup-local-https.sh LAN_IP_OR_HOSTNAME\n' >&2
    exit 2
fi
LAN_HOST="$1"
TLS_DIR=agents/.scratchpad/tls
CA_VALID_DAYS=3650  # Reuse the local trust anchor for ten years.
SERVER_VALID_DAYS=365  # Renew server identity yearly.
RSA_BITS=2048
SAN="DNS:$LAN_HOST"
URL_HOST="$LAN_HOST"
if [[ "$LAN_HOST" == *:* || "$LAN_HOST" =~ ^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
    SAN="IP:$LAN_HOST"
fi
if [[ "$LAN_HOST" == *:* ]]; then
    URL_HOST="[$LAN_HOST]"
fi
umask 077
mkdir -p "$TLS_DIR"
cat > "$TLS_DIR/ca.cnf" <<'CONFIG'
[req]
distinguished_name=subject
x509_extensions=ca
prompt=no
[subject]
CN=TrossenArm Local Development CA
[ca]
basicConstraints=critical,CA:TRUE
keyUsage=critical,keyCertSign,cRLSign
subjectKeyIdentifier=hash
authorityKeyIdentifier=keyid:always
CONFIG
if [[ ! -e "$TLS_DIR/ca.key" && ! -e "$TLS_DIR/ca.crt" ]]; then
    openssl req -x509 -newkey "rsa:$RSA_BITS" -nodes -sha256 -days "$CA_VALID_DAYS" \
        -config "$TLS_DIR/ca.cnf" -keyout "$TLS_DIR/ca.key" -out "$TLS_DIR/ca.crt"
else
    # Fail on partial, expired or invalid CA state instead of changing trusted identity.
    openssl rsa -in "$TLS_DIR/ca.key" -check -noout
    openssl x509 -in "$TLS_DIR/ca.crt" -checkend 0 -noout
fi
cat > "$TLS_DIR/server.cnf" <<CONFIG
[server]
basicConstraints=critical,CA:FALSE
keyUsage=critical,digitalSignature,keyEncipherment
extendedKeyUsage=serverAuth
subjectAltName=$SAN,DNS:localhost,IP:127.0.0.1
CONFIG
openssl req -new -newkey "rsa:$RSA_BITS" -nodes -sha256 -subj "/CN=$LAN_HOST" \
    -keyout "$TLS_DIR/server.key" -out "$TLS_DIR/server.csr"
openssl x509 -req -in "$TLS_DIR/server.csr" -CA "$TLS_DIR/ca.crt" \
    -CAkey "$TLS_DIR/ca.key" -CAcreateserial -days "$SERVER_VALID_DAYS" -sha256 \
    -extfile "$TLS_DIR/server.cnf" -extensions server -out "$TLS_DIR/server.crt"
openssl verify -CAfile "$TLS_DIR/ca.crt" "$TLS_DIR/server.crt"
openssl x509 -in "$TLS_DIR/ca.crt" -outform DER -out "$TLS_DIR/TrossenArm-CA.cer"
openssl x509 -in "$TLS_DIR/ca.crt" -noout -sha256 -fingerprint
cat <<INSTRUCTIONS
Created local HTTPS files in $TLS_DIR.
Transfer only TrossenArm-CA.cer to your Vision Pro and install its certificate profile.
Then open Settings > General > About > Certificate Trust Settings and enable full
trust for TrossenArm Local Development CA. Keep both .key files on this computer.
Apple instructions: https://support.apple.com/en-us/102390

From the project root, start the server after stopping the previous hardware owner:
TROSSEN_WEB_HOST=0.0.0.0 TROSSEN_WEB_SSL_CERTFILE=$TLS_DIR/server.crt TROSSEN_WEB_SSL_KEYFILE=$TLS_DIR/server.key bash web/run-the-server.sh

Open https://$URL_HOST:${TROSSEN_WEB_PORT:-28347}/ on the same LAN.
This script did not install trust or start the robot server.
INSTRUCTIONS
