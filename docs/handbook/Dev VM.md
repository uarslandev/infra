---
tags: [infra, homelab, dev]
---
# Dev VM

A virtual machine on the homelab where coding agents (Claude Code, agy) keep working while your PC is off.
You connect to it, start a task, close the laptop, and look at the result later from the PC, the
browser or your phone.

| | |
| --- | --- |
| Proxmox | VM 111 `dev`, Ubuntu 26.04, 4 cores, 8 GB RAM, 64 GB disk on `tank` |
| Address | 192.168.0.87, `ssh dev` (after `make ssh-config`) |
| Code | `terraform/proxmox/dev_vm.tf`, play "Dev VM" in `homelab.yml`, group `dev` in the inventory |
| Installed by Ansible | `common`, `ssh_access` (your keys only), `docker_host` (Docker + Compose), `node_exporter` |
| Installed by you | the dev environment: the dotfiles bootstrap (zsh, Neovim, herdr, Claude Code with the superpowers plugin, agy, mise, Flutter 3.47.6, ...) |

## Why a separate VM

An agent that runs commands on its own should only be able to break things that don't matter:

- **No data**: no ZFS shares, so no path to Immich, Nextcloud or any other dataset.
- **No homelab secrets**: its play never loads SOPS, and the age key stays on your PC. From the dev VM
  you code; you deploy and handle secrets from the PC.
- **Rebuildable**: code lives in git, tools come from the dotfiles. If the VM breaks, recreate it with
  Terraform and run the bootstrap again.

It still sits on the home network like any other device, so treat what runs there with care (see
"Safety" below).

## Using it

```bash
ssh dev
herdr                 # or attach to the running session
```

Inside herdr it looks like on your PC: Neovim on the left, Claude Code on the right, `ide` for the small
shells below (→ [[Dev environment (dotfiles)]]). Close the terminal or shut down the PC: the session keeps
running.

Ways back into a running session:

- **From the PC**: `ssh dev`, then herdr.
- **From the browser or phone**: start Remote Control in the running Claude session, then continue it
  in the Claude app or on claude.ai/code. The session still runs on the VM.
- **From outside home**: connect WireGuard first (→ [[Networking]]), then the same.
- **Editors over SSH** (e.g. Antigravity, if it supports SSH remotes): open the host `dev`.

## First-time setup (once)

1. `ssh dev`
2. Run the dotfiles bootstrap (the command in `bin/dotfiles`).
3. `claude` and log in; `agy login` for the Antigravity CLI.
4. GitHub: `gh auth login` with a fine-grained token **limited to the project repos** (apex, kata, ...),
   not `infra`. An agent that can push to `infra` could change what later runs as root on every host.
5. Clone the project, start herdr, and give the agent its task.

## Android builds (.aab)

The dev VM runs `flutter analyze` and `flutter test`. It has no JDK, no Android SDK and, on purpose, no
upload key: a signing key does not belong on a box where agents run unattended. Release bundles are
built on the PC (releases are manual anyway). To fetch any file from the VM:

```bash
scp dev:~/apex/build/app/outputs/bundle/release/app-release.aab ~/Downloads/
```

## Safety

- Never `ssh -A dev` (agent forwarding would hand the VM your admin key for every host).
- No age key, no `secrets/` decryption, no `make homelab` from the dev VM.
- One exception, on purpose: `~/.ssh/apex_deploy`, a key that can only run the APEX deploy script on the
  apps VM (status, backup, logs, deploy a commit on `main`). Stolen, it can redeploy APEX at a commit that is
  already on `main`, and nothing else.
- The admin user has passwordless sudo and Docker, so it is effectively root on this VM. That is fine
  because the VM holds nothing; the protection is "nothing here to steal", not the user account.

## Rebuild

```bash
make tf-plan && make tf-apply          # recreates VM 111 (after removing it in Proxmox or tfvars)
make homelab TAGS=dev
make ssh-config
```

Gotcha: on its very first boot the Ubuntu cloud image can fail to rename the network card and come up
with a DHCP address instead of 192.168.0.87. One reboot (`qm reboot 111` on the Proxmox host) applies the
fixed address.
