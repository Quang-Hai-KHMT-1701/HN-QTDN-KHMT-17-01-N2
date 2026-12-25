#!/usr/bin/env bash
# Chạy bộ test của các module TTDN trên một bản sao database.
# Không ảnh hưởng dữ liệu thật: test chạy trên database tạm rồi bị hủy.
#
# Dùng:            ./scripts/run_tests.sh
# Tùy biến:        SOURCE_DB=ttdn_odoo20 TEST_DB=ttdn_test ./scripts/run_tests.sh
set -uo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."

SOURCE_DB=${SOURCE_DB:-ttdn_odoo20}
TEST_DB=${TEST_DB:-ttdn_test}
MODULES=${MODULES:-ttdn_security,nhan_su,quan_ly_van_ban,quan_ly_khach_hang}
TAGS=${TAGS:-/ttdn_security,/nhan_su,/quan_ly_van_ban,/quan_ly_khach_hang}
LOG_FILE=${LOG_FILE:-/tmp/ttdn_tests.log}

echo "Sao chép database $SOURCE_DB -> $TEST_DB ..."
dropdb --if-exists "$TEST_DB"
createdb "$TEST_DB"
pg_dump "$SOURCE_DB" | psql -q -d "$TEST_DB" > /dev/null

echo "Chạy test cho: $MODULES ..."
venv/bin/python odoo-bin.py -c odoo-wsl.conf -d "$TEST_DB" \
    -u "$MODULES" --test-enable --test-tags "$TAGS" --stop-after-init \
    > "$LOG_FILE" 2>&1

status=1
if grep -qE "0 failed, 0 error\(s\) of [1-9][0-9]* tests" "$LOG_FILE"; then
    status=0
fi

grep -E "failed, .*error\(s\)|FAIL:|ERROR: " "$LOG_FILE" | tail -20

dropdb --if-exists "$TEST_DB"

if [ "$status" -eq 0 ]; then
    echo "TEST PASS"
else
    echo "TEST FAIL (xem log: $LOG_FILE)"
fi
exit "$status"
