# Releasing

Releases are published to PyPI by `.github/workflows/release.yml` using
[Trusted Publishing](https://docs.pypi.org/trusted-publishers/). No API
tokens or passwords are stored anywhere.

## One-time setup

1. **PyPI.** Sign in at <https://pypi.org>, open *Your account → Publishing*,
   and add a *pending publisher* (the project does not exist yet):
   - PyPI project name: `balanced-match`
   - Owner: `sashsinha`
   - Repository name: `balanced-match`
   - Workflow name: `release.yml`
   - Environment name: `pypi`
2. **GitHub.** In the repository, open *Settings → Environments*, create an
   environment named `pypi`, and add yourself as a *required reviewer* so
   every upload waits for manual approval. Optionally restrict it to tags
   matching `v*`.
3. **Optional rehearsal.** Repeat both steps on <https://test.pypi.org> with
   an environment named `testpypi`, and add a job that publishes with
   `repository-url: https://test.pypi.org/legacy/`.

## Each release

1. Update `version` in `pyproject.toml` (`uv version 1.2.3`) and move the
   `Unreleased` notes in `CHANGELOG.md` under the new version.
2. Merge to `main` and wait for CI to pass.
3. Tag and push:

   ```console
   git tag -s v1.2.3 -m "balanced-match 1.2.3"
   git push origin v1.2.3
   ```

4. The workflow checks that the tag matches the project version, runs the
   tests, builds and validates the wheel and sdist, then waits for approval
   in the `pypi` environment before uploading.
5. Create a GitHub release for the tag with the changelog entry.
