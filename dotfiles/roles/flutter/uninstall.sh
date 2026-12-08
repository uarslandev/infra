#!/bin/bash
set -e

if [ -d "$HOME/.local/share/flutter" ]; then
  __task "Removing the Flutter SDK from ~/.local/share/flutter"
  _cmd "rm -rf \"$HOME/.local/share/flutter\""
  _task_done
fi
