# Contributing

Please keep changes small and include tests. Use a feature branch, run `python -m pip install -e .` and `python -m unittest discover -s tests -v`, then open a pull request. Include model and firmware for hardware reports, expected behavior and actual feedback. Do not send blind writes to unknown joins. Separate observed behavior, inferred meanings and remote-write validation in the join reference.

Do not commit raw device logs, credentials, network details or personal metadata. Share only reviewed and sanitized snippets using documentation addresses (192.0.2.0/24), and preserve frame lengths after changing payloads. Treat plaintext CIP as trusted-LAN only. Do not include proprietary firmware, SDKs or touchscreen projects. By submitting a contribution, you agree to license it under the project's MIT license.
