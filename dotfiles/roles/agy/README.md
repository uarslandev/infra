# agy

Installs Google's Antigravity CLI (`agy`), a coding agent in the terminal, next to Claude Code.

- Linux: the latest release from Google's manifest (the one the official installer reads), checked
  against its SHA-512, into `~/.local/bin/agy`. Skips the installer's `agy install` step, which edits the
  shell profiles that the `zsh` and `bash` roles own.
- macOS: the Homebrew cask `antigravity-cli`.

Installed once: agy updates itself in the background. To reinstall, remove the binary and rerun.

```bash
dotfiles -t agy
agy --version
agy            # in a project folder; the first run asks for a theme and signs in with Google
```

Uninstall: `dotfiles --uninstall agy` (removes the binary; its settings and sign-in stay).
