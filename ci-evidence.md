# CI evidence

Two workflows ship in `.github/workflows/`:

- `ci.yml` — runs the synthetic harness, asserts `passed 54/54` and
  digest `sha256:0aca5dfc59115a1948715064b56d4002620b0e7124ff5c42b5d20f3617e6334b` in its output, and verifies
  `MANIFEST.sha256` (7 entries). The harness is stdlib-only, so no
  dependency installation is needed.
- `tamper-abort.yml` — copies the evidence directory, appends one byte
  to `REPORT.md` in the copy, and asserts `sha256sum -c` then fails
  with exit code 1. This proves the manifest check actually aborts on
  tampering rather than passing vacuously.

The upstream pin check is a bash script
(`scripts/verify-upstream-pin.sh`, run with `bash ... /path/to/upstream`);
it is not part of hosted CI because the pinned upstream tree is not in
this repository. It was run locally against the pinned tree and passed.

Local equivalents were run before packaging: harness 54/54, manifest
7 OK, tampered copy exit 1, upstream pin script pass against the
pinned tree, and a clean-copy rerun producing byte-identical
`harness.json`/`harness.log` (see `clean-clone-transcript.txt`).

No CI run on a hosted runner is claimed here; the workflows are the
reproducible definition, and the local transcript is the evidence.
