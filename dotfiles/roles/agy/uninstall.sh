#!/bin/bash
set -e

# Removes agy itself; its settings and sign-in stay, so a reinstall starts where it left off.
case "$(uname -s)" in
  Darwin)
    if command -v brew >/dev/null 2>&1 && brew list --cask antigravity-cli >/dev/null 2>&1; then
      __task "Removing agy via Homebrew"
      _cmd "brew uninstall --cask antigravity-cli"
      _task_done
    fi
    ;;
  Linux)
    if [ -f "$HOME/.local/bin/agy" ]; then
      __task "Removing agy"
      _cmd "rm -f $HOME/.local/bin/agy"
      _task_done
    fi
    ;;
esac
