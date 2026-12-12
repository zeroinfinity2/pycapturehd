# Acknowledgments and provenance

Early hardware experiments used [pycrestron-cip](https://github.com/Antonio112009/pycrestron-cip), by Antonio112009 (MIT; copyright 2026 Antonio112009). Thank you to that project's contributors. The shipped client implements the observed recorder-specific CIP subset in Python's standard library; it does not import or bundle the earlier package. The wire fixtures are sanitized derivatives of device feedback and locally generated commands from those experiments. This attribution is retained even though pycrestron-cip is no longer a dependency. See its [license](https://github.com/Antonio112009/pycrestron-cip/blob/main/LICENSE).

Crestron, CAPTURE-HD and CAPTURE-HD-PRO are product/brand names of Crestron Electronics, Inc. This independent project is not affiliated with, endorsed by, or supported by Crestron. No manufacturer firmware, SDK, or touchscreen project is distributed.

The earlier project's MIT notice is reproduced in `LICENSE.pycrestron-cip` as a precaution; it does not imply that the upstream code is bundled here.
