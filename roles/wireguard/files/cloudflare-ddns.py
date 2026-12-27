#!/usr/bin/env python3
"""Update a DNS-only Cloudflare A record with the host's current public IPv4.

Config comes from environment variables (or --env-file):
  CF_DNS_API_TOKEN  Cloudflare API token (Zone:Read, DNS:Edit)
  DDNS_ZONE         Apex zone name (e.g. example.com)
  DDNS_RECORD       Full A-record name (e.g. vpn.example.com)
  DDNS_TTL          TTL in seconds (default: 300)
  DDNS_STATE_FILE   Cached last-synced IPv4 (default: /var/lib/wireguard-ddns/last-ip)

Prints "unchanged" or "updated" to stdout. Never logs the API token.
"""
import argparse
import ipaddress
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

TRACE_URL = "https://1.1.1.1/cdn-cgi/trace"
CF_API = "https://api.cloudflare.com/client/v4"
COMMENT = "Managed by wireguard DDNS (uarslandev/infra)"
TIMEOUT = 10


def load_env_file(path: str) -> None:
    with open(path, encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())


def get_public_ipv4() -> str:
    req = urllib.request.Request(TRACE_URL, headers={"User-Agent": "wireguard-ddns/1"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        body = resp.read().decode("utf-8")
    for line in body.splitlines():
        if line.startswith("ip="):
            return str(ipaddress.IPv4Address(line.split("=", 1)[1].strip()))
    raise RuntimeError("No ip= line in trace response")


def cf_request(token: str, method: str, path: str, payload: dict | None = None) -> dict:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        f"{CF_API}{path}",
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "wireguard-ddns/1",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            result = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Cloudflare API {method} {path} failed ({exc.code}): {detail}") from None
    if not result.get("success"):
        raise RuntimeError(f"Cloudflare API {method} {path} returned errors: {result.get('errors')}")
    return result


def read_cached_ip(path: str) -> str:
    try:
        with open(path, encoding="utf-8") as f:
            return f.read().strip()
    except FileNotFoundError:
        return ""


def write_cached_ip(path: str, ip: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(f"{ip}\n")
    os.replace(tmp, path)


def main() -> int:
    parser = argparse.ArgumentParser(description="Cloudflare IPv4 DDNS updater")
    parser.add_argument("--env-file", help="Optional KEY=VALUE file to load defaults from")
    parser.add_argument("--force", action="store_true", help="Ignore cached IP and verify against Cloudflare")
    args = parser.parse_args()

    if args.env_file:
        load_env_file(args.env_file)

    token = os.environ.get("CF_DNS_API_TOKEN", "").strip()
    zone = os.environ.get("DDNS_ZONE", "").strip()
    record = os.environ.get("DDNS_RECORD", "").strip()
    ttl = int(os.environ.get("DDNS_TTL", "300"))
    state_file = os.environ.get("DDNS_STATE_FILE", "/var/lib/wireguard-ddns/last-ip")

    if not token or not zone or not record:
        print("CF_DNS_API_TOKEN, DDNS_ZONE and DDNS_RECORD are required", file=sys.stderr)
        return 2

    current_ip = get_public_ipv4()
    if not args.force and read_cached_ip(state_file) == current_ip:
        print("unchanged")
        return 0

    zones = cf_request(token, "GET", f"/zones?name={urllib.parse.quote(zone)}")["result"]
    if not zones:
        raise RuntimeError(f"Cloudflare zone not found: {zone}")
    zone_id = zones[0]["id"]

    query = urllib.parse.urlencode({"type": "A", "name": record})
    records = cf_request(token, "GET", f"/zones/{zone_id}/dns_records?{query}")["result"]

    body = {
        "type": "A",
        "name": record,
        "content": current_ip,
        "ttl": ttl,
        "proxied": False,
        "comment": COMMENT,
    }

    if records:
        existing = records[0]
        if (
            existing.get("content") == current_ip
            and existing.get("proxied") is False
            and existing.get("ttl") == ttl
        ):
            write_cached_ip(state_file, current_ip)
            print("unchanged")
            return 0
        cf_request(token, "PUT", f"/zones/{zone_id}/dns_records/{existing['id']}", body)
    else:
        cf_request(token, "POST", f"/zones/{zone_id}/dns_records", body)

    write_cached_ip(state_file, current_ip)
    print("updated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
