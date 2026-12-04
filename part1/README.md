# Docker

```sh
docker build --progress=plain -t full .
docker run --rm full
docker build --progress=plain -f Dockerfile.slim -t slim .
docker image ls full
docker image ls slim
```

برای تمرین cache فقط یک کامنت `app.py` را تغییر دهید و همان دستور نخست را تکرار کنید. برای رجیستری به‌جای `OWNER` نام حساب GitHub را بگذارید و Docker را به GHCR متصل کنید.

```sh
docker tag slim ghcr.io/OWNER/cc-hello:slim
docker push ghcr.io/OWNER/cc-hello:slim
docker image rm ghcr.io/OWNER/cc-hello:slim slim
docker pull ghcr.io/OWNER/cc-hello:slim
docker run --rm ghcr.io/OWNER/cc-hello:slim
```

آزمایش BuildKit در پوشهٔ `secrets` با مقدار ساختگی همراه تمرین انجام می‌شود.

```sh
docker build -f Dockerfile.leaky -t secret-leaky .
docker run --rm secret-leaky
docker build --no-cache -f Dockerfile.secret --secret id=demo,src=secret.txt -t secret-safe .
docker run --rm secret-safe
```
