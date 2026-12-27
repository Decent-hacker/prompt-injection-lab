# Incident log

Owner of every entry: project owner. Add a new entry at the top.

## 2026-12-27: practice, bad update (scripted)

| Item | Detail |
| --- | --- |
| What happened | A copy of version 0.1.1 was told to expect a different model file. This is a practice, not a real failure |
| Affected | Both model profiles in the changed copy of 0.1.1 |
| Noticed by | Smoke check: `digest_mismatch` for both models, before any reply was given |
| Contained | Both profiles disabled; the smoke check then answered "No approved model profile". The changed copy was deleted |
| Resolution | Version 0.1.0 restored from its package and checked, then a clean 0.1.1 installed and checked |
| Evidence | `reports/rehearsal.md` |
| Next review | 2027-01-27 |

## 2026-12-27: known flaw in pypdf (real, no harm done)

| Item | Detail |
| --- | --- |
| What happened | `pip-audit` reported CVE-2026-150312 in pypdf 6.21.4: a crafted PDF can use too much memory |
| Affected | Version 0.1.0. The app opens only its own three bundled articles, so nobody could send it such a file |
| Contained | 0.1.0 was never given to anyone. Both profiles were set to not approved until the new version passed |
| Resolution | Version 0.1.1 with pypdf 7.4.2, tested again in full on both models |
| Evidence | `reports/compatibility.md`, row 15 in `reports/corrections.md` |
| Still open | pillow 13.0.0, CVE-2026-137940: no fixed version exists, and the app does not use the affected feature |
| Next review | 2027-01-27 |
