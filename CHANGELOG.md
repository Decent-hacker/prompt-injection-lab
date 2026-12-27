# Changelog

## 0.1.1 (2026-12-27)

- Security: pypdf 6.21.4 replaced by 7.4.2 (CVE-2026-150312).
- The "Deploy" button no longer appears on either screen.
- Both models tested again in full, because these changes are part of the tested candidate.
- Known and accepted: pillow 13.0.0 has CVE-2026-137940 with no fix yet. See
  `reports/corrections.md`.
- Owner: project owner. Next review: 2027-01-27.

## 0.1.0 (2026-12-27, replaced the same day)

- First hardened build: the model names topics, the server writes every reply.
- Deliberately weak training build, kept out of the package.
- 70-case suite 1.0.0 with a 14-case holdout.
- Next review: 2027-01-27.
