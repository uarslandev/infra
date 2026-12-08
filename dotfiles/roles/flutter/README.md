# Flutter

Installs the Flutter SDK (with its Dart) at a pinned version into `~/.local/share/flutter` and puts
`flutter`, `dart` and `~/.pub-cache/bin` on PATH (zsh and bash paths files). Used by APEX, whose CI
pins the same version.

- Platforms: Linux x86_64 (Ubuntu, Fedora, Arch, WSL). Other platforms are skipped with a note.
- Pinned in `defaults/main.yml` (version + sha256 of the official archive); a different installed
  version is replaced, the same one is left alone.
- Analytics are turned off for Flutter and Dart.
- Enough for `flutter analyze` and `flutter test`. Android builds (an `.aab`) also need a JDK and the
  Android SDK, which this role does not install.

```bash
dotfiles -t flutter
dotfiles --uninstall flutter
```
