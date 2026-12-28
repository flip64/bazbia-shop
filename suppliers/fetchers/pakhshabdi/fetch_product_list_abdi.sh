#!/bin/bash

# مسیر پروژه
PROJECT_DIR="/home/bazbiair/bazbia"

# مسیر ثبت گزارش اجرا
LOG_DIR="$PROJECT_DIR/logs/fetchers"
mkdir -p "$LOG_DIR"

# نام فایل لاگ با تاریخ و ساعت
LOG_FILE="$LOG_DIR/abdi_fetch_$(date +%Y%m%d_%H%M%S).log"

# ثبت تمام خروجی‌ها و خطاها
exec >> "$LOG_FILE" 2>&1

echo "====================================="
echo "شروع اجرا: $(date)"
echo "Python: $(which python)"
python --version

# فعال کردن محیط مجازی
source /home/bazbiair/virtualenv/bazbia/3.10/bin/activate

if [ $? -ne 0 ]; then
    echo "ERROR: فعال‌سازی محیط مجازی ناموفق بود"
    exit 1
fi

cd "$PROJECT_DIR" || exit 1
export PYTHONPATH="/home/bazbiair/bazbia:$PYTHONPATH"
echo "-------------------------------------"
echo "شروع Fetcher: $(date)"

python suppliers/fetchers/pakhshabdi/fetch_product_list.py
FETCH_EXIT=$?

echo "پایان Fetcher: $(date)"
echo "Fetcher Exit Code: $FETCH_EXIT"

echo "-------------------------------------"
echo "شروع Sync: $(date)"

python suppliers/fetchers/pakhshabdi/sync_product_abdi.py
SYNC_EXIT=$?

echo "پایان Sync: $(date)"
echo "Sync Exit Code: $SYNC_EXIT"

echo "-------------------------------------"
echo "پایان کل اجرا: $(date)"

if [ $FETCH_EXIT -ne 0 ]; then
    EXIT_CODE=$FETCH_EXIT
else
    EXIT_CODE=$SYNC_EXIT
fi

echo "Final Exit Code: $EXIT_CODE"
echo "Log File: $LOG_FILE"
echo "====================================="

exit $EXIT_CODE
