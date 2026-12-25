#!/usr/bin/env bash
# Chạy một lệnh với sudo, lấy mật khẩu từ file .env (biến SUDO_PASSWORD).
# Dùng: ./scripts/sudo_run.sh apt-get install -y ten-goi
# Không in mật khẩu ra log.
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."

if [ ! -f .env ]; then
    echo "Thiếu file .env ở thư mục gốc dự án." >&2
    exit 1
fi

# shellcheck disable=SC1091
. ./.env
: "${SUDO_PASSWORD:?Chưa điền SUDO_PASSWORD trong .env}"

printf '%s\n' "$SUDO_PASSWORD" | sudo -S -- "$@"
