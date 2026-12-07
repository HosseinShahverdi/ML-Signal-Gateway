# Contributing

1. Create a branch from `main` (`feature/...`, `fix/...`, `docs/...`).
2. Run the tests before pushing: `python -m pytest -q`.
3. Open a pull request into `main`; keep it focused on one change.
4. Releases: raise `VERSION` in `app/core/engine.py`, then publish a GitHub release with tag `vX.Y.Z`.
   GitHub Actions builds the Windows zip and the in-app updater picks it up.
