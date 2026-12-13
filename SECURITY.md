# Security Policy

## Supported versions

free-tier-ledger is at an early stage (0.x). Security fixes are applied to
the latest release only.

| Version | Supported |
|---|---|
| 0.1.x | Yes |

## Reporting a vulnerability

Please report security issues privately through GitHub's
[private vulnerability reporting](https://github.com/cecue01/free-tier-ledger/security/advisories/new)
for this repository, rather than opening a public issue.

Include: the version affected, a description of the issue, and steps to
reproduce if you have them. The maintainer will acknowledge the report and
work on a fix; please allow reasonable time before public disclosure.

## Scope notes

free-tier-ledger is a local CLI: it reads and writes a JSON ledger file on
your machine and makes no network requests. It never asks for provider
credentials or API tokens. If any future version adds optional provider
integrations, they will be opt-in and documented here.

Do not include tokens, passwords, or account identifiers in bug reports,
issues, or pull requests.
