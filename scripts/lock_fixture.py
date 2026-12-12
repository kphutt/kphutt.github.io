"""A small versions.tf and lock file with made-up versions, for the lock check's and the fixer's tests.

Those tests use this instead of infra/, so a provider bump does not break them. One test in
test_check_infra.py checks the committed infra/ files. Not a test module.
"""

GOOGLE = "~> 7.3.0"
GOOGLE_BETA = "~> 7.3.0"
ARCHIVE = "~> 2.2.0"
CLOUDFLARE = "~> 5.1.0"

VERSIONS = f"""terraform {{
  required_providers {{
    google = {{
      source  = "hashicorp/google"
      version = "{GOOGLE}"
    }}
    # a comment
    google-beta = {{
      source  = "hashicorp/google-beta"
      version = "{GOOGLE_BETA}"
    }}
    archive = {{
      source  = "hashicorp/archive"
      version = "{ARCHIVE}"
    }}
    cloudflare = {{
      source  = "cloudflare/cloudflare"
      version = "{CLOUDFLARE}"
    }}
  }}
}}
"""


def _block(source: str, version: str, constraints: str) -> str:
    return f"""provider "registry.opentofu.org/{source}" {{
  version     = "{version}"
  constraints = "{constraints}"
  hashes = [
    "h1:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa=",
    "zh:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
  ]
}}
"""


LOCK = (
    "# This file is maintained automatically by \"tofu init\".\n"
    "# Manual edits may be lost in future updates.\n\n"
    + "\n".join([
        _block("cloudflare/cloudflare", "5.1.4", CLOUDFLARE),
        _block("hashicorp/archive", "2.2.9", ARCHIVE),
        _block("hashicorp/google", "7.3.2", GOOGLE),
        _block("hashicorp/google-beta", "7.3.2", GOOGLE_BETA),
    ])
)
