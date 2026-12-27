#!/usr/bin/env python3
"""Sync YouTube Music and SoundCloud playlists into Jellyfin's music library via yt-dlp.

Config files in /srv/appdata/playlist-sync (override via env vars):
  playlists.txt  One playlist URL per line (optional "Folder Name | https://..." prefix).
  cookies.txt    Optional Netscape-format browser cookies for private/liked playlists.
  archive.txt    Tracks already downloaded (managed by yt-dlp).

Downloads audio as Opus with embedded metadata + cover art into:
  /srv/jellyfin/media/music/playlists/<playlist>/
and refreshes a .m3u playlist per subfolder so Jellyfin indexes each playlist automatically.
"""
import os
import pathlib
import subprocess
import sys

YTDLP = os.environ.get("PLAYLIST_SYNC_YTDLP", "/opt/playlist-sync/venv/bin/yt-dlp")
CONFIG_DIR = pathlib.Path(os.environ.get("PLAYLIST_SYNC_CONFIG_DIR", "/srv/appdata/playlist-sync"))
OUTPUT_DIR = pathlib.Path(os.environ.get("PLAYLIST_SYNC_OUTPUT_DIR", "/srv/jellyfin/media/music/playlists"))
AUDIO_EXTS = {".opus", ".m4a", ".mp3", ".flac", ".ogg", ".wav"}


def parse_playlists(path: pathlib.Path) -> list[tuple[str | None, str]]:
    if not path.exists():
        return []
    entries: list[tuple[str | None, str]] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "|" in line:
            name, url = line.split("|", 1)
            entries.append((name.strip().replace("/", "_"), url.strip()))
        else:
            entries.append((None, line))
    return entries


def refresh_m3u_files(base: pathlib.Path) -> None:
    if not base.exists():
        return
    for folder in sorted(p for p in base.iterdir() if p.is_dir()):
        tracks = sorted(
            f for f in folder.iterdir() if f.is_file() and f.suffix.lower() in AUDIO_EXTS
        )
        m3u_path = base / f"{folder.name}.m3u"
        if not tracks:
            continue
        lines = ["#EXTM3U", *(f"{folder.name}/{t.name}" for t in tracks)]
        m3u_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    playlists_file = CONFIG_DIR / "playlists.txt"
    cookies_file = CONFIG_DIR / "cookies.txt"
    archive_file = CONFIG_DIR / "archive.txt"

    entries = parse_playlists(playlists_file)
    if not entries:
        print(f"No playlists configured in {playlists_file}; nothing to do.")
        return 0

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)

    failed = 0
    for custom_name, url in entries:
        folder_tmpl = custom_name if custom_name else "%(playlist_title,playlist_id)s"
        out_tmpl = str(OUTPUT_DIR / folder_tmpl / "%(title)s [%(id)s].%(ext)s")

        cmd = [
            YTDLP,
            "--extract-audio",
            "--audio-format", "opus",
            "--audio-quality", "0",
            "--embed-metadata",
            "--embed-thumbnail",
            "--convert-thumbnails", "jpg",
            "--download-archive", str(archive_file),
            "--ignore-errors",
            "--no-overwrites",
            "--yes-playlist",
            "--js-runtimes", "node",
            "--output", out_tmpl,
        ]
        if cookies_file.exists() and cookies_file.stat().st_size > 0:
            cmd.extend(["--cookies", str(cookies_file)])
        cmd.append(url)

        print(f"Syncing {custom_name or url}...", flush=True)
        proc = subprocess.run(cmd, check=False)
        if proc.returncode != 0:
            print(f"Warning: yt-dlp exited {proc.returncode} for {url}", file=sys.stderr)
            failed += 1

    refresh_m3u_files(OUTPUT_DIR)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
