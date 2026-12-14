# Address-book label stored as raw HTML
Severity: low
Root cause: label field is not sanitized on write

## Notes
The own-account UI escapes the label, so XSS is not proven yet. Needs an
impact statement and the affected version before this is worth filing.
