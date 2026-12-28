# postfiatd feature/amendment registry

Static source analysis of amendment definitions, the supported set, and
obsolete/retired handling at pinned commit
`0085a1ff885d6a446369cf73a4430f75af22be55`, plus a synthetic Python
standard-library model of its registry rules.

The harness does **not** execute postfiatd. It re-implements miniature
versions of rules read from source and checks 54 hand-derived cases.

## Run

```sh
python3 evidence/2026-12-27-amendmentregistry/harness/model.py
# passed 54/54
# digest sha256:0aca5dfc59115a1948715064b56d4002620b0e7124ff5c42b5d20f3617e6334b
```

Verify the pinned source tree (read-only, hashes only):

```sh
bash evidence/2026-12-27-amendmentregistry/scripts/verify-upstream-pin.sh /path/to/upstream
```

Verify pack integrity:

```sh
cd evidence/2026-12-27-amendmentregistry && sha256sum -c MANIFEST.sha256
```

Layout: `evidence/2026-12-27-amendmentregistry/REPORT.md` (findings with
file:line citations), `INDEX.md` (file map), `harness/model.py`,
`logs/` (unedited harness output), `scripts/verify-upstream-pin.sh`,
`clean-clone-transcript.txt`, `MANIFEST.sha256`.
