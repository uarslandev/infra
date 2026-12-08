#!/usr/bin/env bash
# Lists every web address the homelab serves, built from the repo (so it stays current):
#   LAN/VPN: Traefik routes of the enabled stacks + traefik_external_routes  -> https://<name>.home.<domain>
#   Public:  the Cloudflare Tunnel hostnames in terraform/cloudflare/tunnel.tf
# The domain comes from SOPS (same derivation as homelab_public_domain in group_vars/all.yml).
#   scripts/homelab/urls.sh        (or: make urls)
set -euo pipefail
cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"

url=$(sops decrypt --extract '["jellyfin_published_url"]' secrets/homelab.sops.yml)
DOMAIN=$url python3 - <<'EOF'
import os, re
from pathlib import Path
from urllib.parse import urlsplit

import yaml

domain = urlsplit(os.environ["DOMAIN"]).hostname.split(".", 1)[1]
docker_vars = yaml.safe_load(Path("inventories/homelab/group_vars/docker_hosts.yml").read_text())

lan = {}
for stack in docker_vars.get("stacks_enabled", []):
    compose = Path(f"stacks/{stack}/compose.yml")
    if compose.exists():
        for name in re.findall(r"Host\(`([a-z0-9-]+)\.\$\{LOCAL_DOMAIN\}`\)", compose.read_text()):
            lan[name] = stack
for route in docker_vars.get("traefik_external_routes", []):
    lan[route["name"]] = route["url"].split("//", 1)[1].split("/", 1)[0]

tunnel = Path("terraform/cloudflare/tunnel.tf").read_text()
public = {}
for key, prefix in re.findall(r'(\w+)_hostname\s*=\s*"?([a-z0-9-]*\.?)\$?\{?var\.zone_name', tunnel):
    public[prefix + domain] = key.replace("_", " ")

print("Home network and VPN only:")
for name in sorted(lan):
    print(f"  {'https://' + name + '.home.' + domain:<52}  {lan[name]}")
print("\nPublic (Cloudflare Tunnel):")
for host in sorted(public):
    print(f"  {'https://' + host:<52}  {public[host]}")
EOF
