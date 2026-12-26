# Engineering Decisions

## Official contract before inferred details
The official benchmark guide is authoritative. It requires `role` and `freshness` in `/find`; role may be null, and freshness may be null or `{max_age_days: positive integer}`. Responses have strict byte caps, and endpoint redirects are disallowed.

## Search provider
Use `source.search_url` first when supplied. Avoid a mandatory external search provider or API key; if no source is available, return an honest empty result set unless an explicitly configured provider exists.

## Authentication
Use the provided benchmark account only for the target benchmark test site. Prefer supplied cookie, then a site-specific HTTP login; browser fallback remains optional. Never bypass CAPTCHA/MFA or access controls.

## Persistence
Start with bounded in-memory document/session cache to avoid introducing a database dependency or credential persistence. Private cache namespaces must not cross accounts.

## Produck workflow review
No local workflow matched. The network workflow search was blocked by a refused local Produck daemon connection; no workflow capability will be claimed until a real workflow is available and used.
