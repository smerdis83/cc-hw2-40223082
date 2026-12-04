"""Drain a queue filled by concurrent_join.py using concurrent /next calls."""

import argparse
import json
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://localhost:8000")
    parser.add_argument("--count", type=int, default=200)
    args = parser.parse_args()
    if args.count < 1:
        parser.error("count must be positive")
    url = args.url.rstrip("/") + "/next"
    start = threading.Event()

    def take():
        start.wait()
        try:
            with urlopen(Request(url, method="POST"), timeout=60) as response:
                return response.status, response.read().decode("utf-8")
        except HTTPError as error:
            return error.code, error.read().decode("utf-8")
        except (URLError, OSError) as error:
            return 0, str(error)

    with ThreadPoolExecutor(max_workers=args.count) as pool:
        futures = [pool.submit(take) for _ in range(args.count)]
        start.set()
        results = [future.result() for future in futures]

    actual = Counter(body for status, body in results if status == 200)
    expected = Counter(f"student-{i:03d}" for i in range(args.count))
    final = take()
    missing = list((expected - actual).elements())
    extra = list((actual - expected).elements())
    errors = [(status, body) for status, body in results if status != 200]
    passed = not (missing or extra or errors) and final == (404, "empty")
    print(json.dumps({
        "sent": args.count,
        "taken": sum(actual.values()),
        "missing_names": missing,
        "extra_names": extra,
        "errors": errors,
        "final_next": final,
        "passed": passed,
    }, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
