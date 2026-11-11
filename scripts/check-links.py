#!/usr/bin/env python3
"""Validate affiliate URLs. Follow redirects. Browser UA. Report 200 / 503-captcha / 404."""

from __future__ import annotations

import csv
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
TAG = "peeksyshop-20"


def check(url: str) -> tuple[str, str, str]:
    body = Path("/tmp") / ("lista-peeksy-curl-" + url.split("/dp/")[1].split("?")[0] + ".body")
    cmd = [
        "curl",
        "-sS",
        "-L",
        "--compressed",
        "--max-redirs",
        "8",
        "--max-time",
        "30",
        "-A",
        UA,
        "-o",
        str(body),
        "-w",
        "%{http_code}\t%{url_effective}",
        "-D",
        str(body) + ".hdr",
        url,
    ]
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        return ("ERROR", p.stderr.strip() or p.stdout.strip(), url)
    code, final = (p.stdout.strip().split("\t", 1) + [""])[:2]
    text = body.read_text(errors="ignore") if body.exists() else ""
    low = text.lower()
    captcha = (
        "validatecaptcha" in low
        or "opfcaptcha" in low
        or "sorry, we just need to make sure you're not a robot" in low
    )
    notfound = code == "404" or "sorry! we couldn't find that page" in low
    if notfound:
        status = "404"
    elif captcha:
        status = f"{code}-captcha"
    else:
        status = code
    return (status, final, url)


def main() -> int:
    rows = list(csv.DictReader((ROOT / "data" / "links.csv").open(newline="", encoding="utf-8")))
    print("n\tasin\tstatus\turl\tfinal")
    worst = 0
    for row in rows:
        asin = row["asin"].strip()
        url = f"https://www.amazon.ca/dp/{asin}?tag={TAG}"
        status, final, _ = check(url)
        print(f"{row['n']}\t{asin}\t{status}\t{url}\t{final}")
        if status == "404":
            worst = 2
        elif not str(status).startswith("200") and worst < 1:
            worst = 1
    return worst


if __name__ == "__main__":
    sys.exit(main())
