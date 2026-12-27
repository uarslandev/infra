# Homelab inventory

Current state after the rebuild on 2026-10-15. IPs, hostnames, MACs and domains are intentionally left out (public repo).
What existed before the rebuild is summarised under "Removed in the rebuild" below.

## Host

| Item | Value |
| --- | --- |
| Proxmox VE | 9.2.4 |
| CPU / RAM | 12 threads (Xeon E5-2620 v2), 62 GB |
| Boot disk | 120 GB SATA SSD, OS only (~17 % used); ~116,800 power-on hours: plan a replacement |
| Data pool `tank` | mirror 2 × 2 TB HDD, ONLINE; one disk has 2 reallocated sectors (watch SMART) |

## Guests (all managed by Terraform, disks on `tank`)

| ID | Type | Name | OS | Purpose |
| --- | --- | --- | --- | --- |
| 110 | VM | apps | Ubuntu 26.04 | Docker host for all stacks (8 cores, 24 GB) |
| 111 | VM | dev | Ubuntu 26.04 | Remote dev box for coding agents, Docker (4 cores, 8 GB, 192.168.0.87); no ZFS shares, no homelab secrets |
| 120 | LXC | adguard | Ubuntu 26.04 | LAN DNS (AdGuard Home v0.107.78; 2 cores, 2 GB, 8 GB disk for 23 blocklists) |
| 121 | LXC | wireguard | Ubuntu 26.04 | WireGuard VPN (5 peers, config restored unchanged) and WGDashboard v4.3.4 (since 2026-11-16; 2 GB for its frontend build) |

## Stacks on `apps`

| Stack | Version | Data |
| --- | --- | --- |
| immich | v3.1.0, Postgres 14 + vectorchord 0.4.3 | `tank/immich` (17,013 assets, 165 GB) |
| nextcloud | 34.0.2, MariaDB 12.3.2, Redis 8.10.0, cron container | `tank/nextcloud` (109 GB) |
| jellyfin | 10.11.11 (CPU transcoding) | `tank/jellyfin` |
| syncthing | 2.1.3 | `tank/syncthing` |
| traefik | v3.7.14 + docker-socket-proxy v0.5.0 | `tank/appdata/traefik` (ACME cert) |
| monitoring | Prometheus 3.15.0, Alertmanager 0.34.1, Grafana 13.2.4, cAdvisor, blackbox, pve-exporter | `tank/appdata/{prometheus,alertmanager,grafana}` |
| cloudflared | 2026.8.3 | none (token in SOPS) |
| apex | PocketBase 0.40.5, built on the VM from `uarslandev/apex` at the pinned `apex_version` | `tank/apex` (new, empty on 2026-10-16) |

## Public routes (Cloudflare Tunnel, `terraform/cloudflare`)

| Hostname | Paths | Target | Checked from outside (2026-10-16) |
| --- | --- | --- | --- |
| `apex-api.<domain>` | `^/api/`, except superuser sign-in (`/api/collections/_superusers/`, also by ID) and admin APIs (settings, backups, logs, crons, collection schema), any case | `127.0.0.1:8090` | `/api/health` 200; `/_/`, `/`, superuser sign-in, admin APIs 404; `..` tricks only redirect to `/_/` → 404; 3rd quick bad sign-in → 429 |
| everything else | | `http_status:404` | |

## Removed in the rebuild

servarr (Fedora VM), pterodactyl VM, nas-share, nginxproxymanager (LXC, then briefly a stack; replaced by Traefik), the old adguard and wireguard LXCs (Debian),
Dockge, Forge, GPU passthrough (Quadro K420 too old for current drivers), 7,279 legacy snapshots.
Cleaned up on 2026-10-16: TeamSpeak, Forge (`tank/forge`), Firefly III (`tank/firefly_iii`), `/tank/docker-backup`,
`/tank/dockge`, `/tank/config`, old ISOs/templates. Kept: `tank/legacy` (pre-rebuild DB dumps, held) until backups exist.
