# صف نوبت آزمایشگاه

بردیا نصیری · 40223082

از پوشهٔ `part2`:

```sh
python -m pip install -r requirements-dev.txt
pytest
```

`.env.example` را به `.env` کپی کنید و برای `APP_PORT` یک پورت آزاد مانند `8000` بگذارید. فایل `.env` در Git قرار نمی‌گیرد.

## سناریوی تک‌نسخه و ماندگاری فایل

```sh
docker compose -f compose.yaml -f compose.single.yaml up -d --build
docker compose -f compose.yaml -f compose.single.yaml exec app cat /data/queue.txt
docker compose -f compose.yaml -f compose.single.yaml rm --stop --force app
docker compose -f compose.yaml -f compose.single.yaml up -d --no-deps app
docker compose -f compose.yaml -f compose.single.yaml exec app cat /data/queue.txt
```

کالکشن `postman/lab-queue.postman_collection.json` را در Postman وارد کنید و `baseUrl` را با `APP_PORT` هماهنگ کنید. برای سناریوی ماندگاری حداقل یک اسم در صف بماند. `GET /health` متن `ok`، `POST /join` با بدنهٔ `{"name":"Ali"}` شمارهٔ طول صف و `POST /next` نام نفر اول را برمی‌گرداند. نام نامعتبر وضعیت ۴۰۰ و صف خالی در `/next` وضعیت ۴۰۴ با متن `empty` دارد.

## سه replica و صف فایل‌محور

```sh
docker compose -f compose.yaml -f compose.single.yaml down
docker compose -p queue-scale up -d --build --scale app=3
docker compose -p queue-scale ps
python tools/concurrent_join.py --url http://localhost:8000 --drain
python tools/concurrent_join.py --url http://localhost:8000
python tools/concurrent_next.py --url http://localhost:8000
docker compose -p queue-scale logs --tail 30 proxy
```

آزمایش‌های همزمانی را روی صف خالی اجرا کنید. شناسهٔ پروژهٔ Compose، حجم آزمایش را از حجم سناریوی تک‌نسخه جدا می‌کند. فقط Nginx پورت میزبان می‌گیرد و با DNS داخلی Docker آدرس replicaها را پیدا می‌کند. هر عملیات فایل `queue.lock` را با descriptor مستقل قفل می‌کند. هر دو عمل نام را در همان پوشه با فایل موقت و `os.replace` ثبت می‌کنند.

## Redis و پایش

در `.env` رمز آزمایش محلی `REDIS_PASSWORD` و پورت آزاد `PROMETHEUS_PORT` را تعیین کنید. برای اجرای همزمان با نسخهٔ فایل‌محور از فایل محیطی جدا با پورت دیگری استفاده کنید.

```sh
docker compose -p queue-redis -f compose.redis.yaml up -d --build --scale app=3
python tools/concurrent_join.py --url http://localhost:8000 --drain
python tools/concurrent_join.py --url http://localhost:8000
python tools/concurrent_next.py --url http://localhost:8000
docker compose -p queue-redis -f compose.redis.yaml -f compose.monitor.yaml up -d --build --scale app=3
python tools/monitor-load.py --url http://localhost:8000
```

در Prometheus، صفحهٔ `/targets` سه مقصد `app` و یک مقصد `db` را نمایش می‌دهد. برای بازسازی Redis، ابتدا یک نام در صف بگذارید و برای ثبت AOF دست‌کم دو ثانیه صبر کنید. سپس:

```sh
docker compose -p queue-redis -f compose.redis.yaml -f compose.monitor.yaml rm --stop --force db
docker compose -p queue-redis -f compose.redis.yaml -f compose.monitor.yaml up -d db
docker compose -p queue-redis -f compose.redis.yaml -f compose.monitor.yaml ps
```

Redis با `RPUSH` طول جدید را اتمیک برمی‌گرداند و `LPOP` نام اول را اتمیک حذف می‌کند. AOF روی named volume است و تنظیم `everysec` در قطع ناگهانی ممکن است آخرین حدود یک ثانیه از تغییرات را از دست بدهد.

## GitHub

در تنظیمات Pages گزینهٔ GitHub Actions را به‌عنوان Source انتخاب کنید. روی شاخهٔ پیش‌فرض گردش کار پس از آزمون‌ها ایمیج را در GHCR منتشر می‌کند، سایت را deploy می‌کند و tag می‌سازد. در GitHub Actions، گردش کار `Deploy a Git tag` با نام یک tag موجود همان صفحه را بازیابی می‌کند. برای بازیابی نسخهٔ سرویس از tag نسخه‌دار GHCR استفاده کنید.
