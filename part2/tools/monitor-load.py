"""Generate repeated, separated batches and invalid requests for Prometheus."""

import argparse
import subprocess
import sys
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://localhost:8000")
    parser.add_argument("--batches", type=int, default=6)
    parser.add_argument("--pause", type=int, default=15)
    args = parser.parse_args()
    tool = Path(__file__).with_name("concurrent_join.py")
    for batch in range(1, args.batches + 1):
        print(f"Batch {batch}/{args.batches}", flush=True)
        subprocess.run(
            [sys.executable, str(tool), "--url", args.url, "--drain"], check=True
        )
        for _ in range(5):
            request = Request(
                args.url.rstrip("/") + "/join", data=b'{"name":""}',
                headers={"Content-Type": "application/json"},
            )
            try:
                with urlopen(request, timeout=5) as response:
                    raise RuntimeError(f"Unexpected status {response.status}")
            except HTTPError as error:
                if error.code != 400:
                    raise
        print("Five invalid names returned HTTP 400", flush=True)
        if batch != args.batches:
            time.sleep(args.pause)


if __name__ == "__main__":
    main()
