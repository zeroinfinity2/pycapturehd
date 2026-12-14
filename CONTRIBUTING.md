# Contributing

Please keep changes small and include tests. Use a feature branch, run `python -m pip install -e .` and `python -m unittest discover -s tests -v`, then open a pull request. Include model and firmware for hardware reports, expected behavior and actual feedback. Do not send blind writes to unknown joins. Separate observed behavior, inferred meanings and remote-write validation in the join reference.

Do not commit raw device logs, credentials, network details or personal metadata. Share only reviewed and sanitized snippets using documentation addresses (192.0.2.0/24), and preserve frame lengths after changing payloads. Treat plaintext CIP as trusted-LAN only. Do not include proprietary firmware, SDKs or touchscreen projects. By submitting a contribution, you agree to license it under the project's MIT license.

## Releasing (maintainer)

PyPI releases are published by the `Publish to PyPI` workflow ([.github/workflows/publish.yml](.github/workflows/publish.yml)) through PyPI trusted publishing; no API token is stored.

1. Set `__version__` in `src/pycapturehd/__init__.py` and add a matching `## X.Y.Z — date` entry at the top of `CHANGELOG.md` (a test enforces this).
2. Run the tests and the hardware smoke test (`python examples/smoke_test.py ADDRESS --test-mode`), then commit.
3. Tag and push: `git tag -a vX.Y.Z -m "pycapturehd X.Y.Z"` and `git push origin main vX.Y.Z`.
4. On GitHub, create a release from the tag. Publishing the release runs the workflow, which tests, builds, checks that the built version matches the tag, and uploads to PyPI.

If a release's tagged commit predates the workflow, run it from the **Actions** tab instead (**Publish to PyPI → Run workflow** on `main`) and enter the version; it refuses to publish if the version does not match the code.
