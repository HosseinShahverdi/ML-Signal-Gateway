# In-app updates (Windows program and Android app)

Both apps use one release channel: **GitHub Releases** of this repository.

## Publishing a release

1. Raise `VERSION` in `app/core/engine.py` (and, in Phase 2, `versionName`/`versionCode` of the Android app).
2. Push a tag: `git tag v1.0.1 && git push origin v1.0.1`.
3. GitHub Actions (`.github/workflows/release.yml`) runs the tests, builds `PSB-Gateway-Windows-1.0.1.zip`
   (used by the in-app updater) and `PSB-Gateway-Setup-1.0.1.exe` (Inno Setup installer for first-time
   installs), writes `SHA256SUMS.txt` and publishes the Release. Phase 2 adds
   `PSB-Gateway-Android-1.0.1.apk` to the same job.

## Windows program (done)

- Settings > Updates: repository, GitHub token (needed while the repo is private; stored encrypted),
  "Check for updates at start", Check now, Download and install.
- The download is checked against `SHA256SUMS.txt`; a mismatch is discarded.
- The update is applied after PSB closes (a small script waits for the process, copies the new files over the
  install folder — never the data folder — and restarts PSB).
- Running from source, the updater downloads the release source zip instead.
- Admin can force updates: App control > "Minimum PC client" — older clients are asked to update.

## Android app (Phase 2, same channel)

- On start and once a day the app reads the latest release (through the admin's PSB server, so members need no
  GitHub token) and compares it with its own version.
- Optional update: a banner with release notes. Required update (below App control > "Minimum mobile app"):
  a blocking screen.
- Install: the APK is downloaded, its SHA-256 checked against `SHA256SUMS.txt`, and Android's package installer
  is opened (`REQUEST_INSTALL_PACKAGES`). If the app is later published on Google Play, the Play In-App Updates
  API replaces this path.
