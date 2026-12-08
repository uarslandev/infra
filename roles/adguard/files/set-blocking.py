#!/usr/bin/env python3
"""Make AdGuard Home's block lists, own rules and rate limit match the JSON given as argv[1]:

    {"filters": ["https://...", ...], "user_rules": ["...", ...], "ratelimit": 0}

Block lists are an exact list (anything else is removed); a list that is already there keeps its id
and its downloaded copy. Prints "unchanged" or "changed". Only on change: stop AdGuard, write the
config, start it again (AdGuard downloads new lists right after starting).
Everything else in AdGuardHome.yaml (managed in the web UI) is left as is.
"""
import json
import os
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlsplit

import yaml

CONFIG = "/opt/AdGuardHome/AdGuardHome.yaml"
desired = json.loads(sys.argv[1])
if not isinstance(desired["ratelimit"], int) or not all(
    isinstance(x, str) for x in desired["filters"] + desired["user_rules"]
):
    sys.exit("expected filters/user_rules as lists of strings and ratelimit as an integer")
desired["filters"] = list(dict.fromkeys(desired["filters"]))  # drop duplicate URLs, keep order


def list_name(url):
    """Short label for the web UI, e.g. "hagezi ultimate" or "big.oisd.nl"."""
    parts = urlsplit(url)
    stem = parts.path.rstrip("/").rsplit("/", 1)[-1].removesuffix(".txt")
    if "/hagezi/" in parts.path:
        return f"hagezi {stem}"
    return f"{parts.hostname} {stem}".strip()


with open(CONFIG, encoding="utf-8") as f:
    config = yaml.safe_load(f)

current = config.get("filters") or []
by_url = {flt["url"]: flt for flt in current}
next_id = max([int(time.time())] + [int(flt["id"]) for flt in current]) + 1

filters = []
for url in desired["filters"]:
    flt = dict(by_url.get(url) or {"url": url, "name": list_name(url), "id": next_id})
    if url not in by_url:
        next_id += 1
    flt["enabled"] = True
    filters.append(flt)

dns = config.setdefault("dns", {})
changed = (
    filters != current
    or (config.get("user_rules") or []) != desired["user_rules"]
    or dns.get("ratelimit") != desired["ratelimit"]
)
if not changed:
    print("unchanged")
    sys.exit(0)

config["filters"] = filters
config["user_rules"] = desired["user_rules"]
dns["ratelimit"] = desired["ratelimit"]

# Write a complete copy first (mkstemp: mode 0600), then swap it in, so a failed write never leaves
# AdGuard stopped with a truncated config.
fd, tmp = tempfile.mkstemp(dir=os.path.dirname(CONFIG), prefix=".AdGuardHome.yaml.")
try:
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        yaml.safe_dump(config, f, sort_keys=False, allow_unicode=True)
    subprocess.run(["systemctl", "stop", "AdGuardHome"], check=True)
    os.replace(tmp, CONFIG)
finally:
    if os.path.exists(tmp):
        os.unlink(tmp)
    subprocess.run(["systemctl", "start", "AdGuardHome"], check=True)
print("changed")
