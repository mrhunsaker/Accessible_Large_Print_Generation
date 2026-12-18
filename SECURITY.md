# Security policy

## Reporting a vulnerability

Please report suspected vulnerabilities privately through
[GitHub private vulnerability reporting](https://github.com/mrhunsaker/LargePrintText_LuaSystem/security/advisories/new).
Do not open a public issue with exploit details, credentials, document
contents, or reproduction data that could expose someone's information.

The maintainers will acknowledge the report, assess the affected versions,
and coordinate a fix and disclosure. The `master` branch is the supported
development version; no formal release support matrix has been established.

## Local GUI security boundary

Large Print Studio is a loopback-only development tool, not a public web
service. Its server rejects non-loopback bind addresses. Do not expose it
through a tunnel, reverse proxy, public listener, or untrusted network.

The application uses these safeguards:

- an allowlist of filter IDs, output formats, and utility actions
- validated UEB/EBAE, list-mode, and fill-in-length options
- argument-array subprocess calls without a shell
- subprocess timeouts and temporary-directory cleanup
- Markdown, reference-file, and request-size limits
- ODT/DOCX reference-file validation and base64 validation
- same-origin POST checks, loopback host validation, and security response
  headers
- a sandboxed preview iframe with a restrictive content security policy
- semantic landmarks, explicit ARIA relationships, keyboard-operable NiceGUI
  controls, visible focus, and reduced-motion styles
- raw HTML and smart typography disabled for deterministic conversion

These controls reduce risk but do not make untrusted documents safe for every
Pandoc extension or output format. Review documents before sharing them.

## Dependencies and secrets

The GUI uses the pinned NiceGUI 3.12.0 dependency in `pyproject.toml` and
`uv.lock` and the existing Pandoc executable; it does not require credentials.
NiceGUI, uv, and their transitive dependencies should be reviewed and updated
through the normal contribution process, including deliberate lockfile updates. Do not commit API keys, passwords, private keys,
document contents, or local configuration.
Keep the checked-in reference document free of sensitive metadata.

If you add a dependency or deployment option, update this policy and the
contribution guide, and assess network access, authentication, supply-chain,
and data-retention implications before merging.
