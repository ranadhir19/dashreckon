# Compliance record — dashreckon

Summary of the IP/legal compliance record for this deliverable.
This file is the in-tree record for the dashreckon repository.

- **Name:** `dashreckon`, coined for this deliverable. Collision
  check (2026-12-06, live, before building): GitHub repository
  search for the name returned 0 results; PyPI and npm returned
  404 (free); the name is absent from the author's own GitHub
  namespace. Full record in `NAME_CHECK.md`. This is registry
  evidence, not a trademark clearance; no trademark search was run.
- **Originality:** the idea — certify an AI-assembled dashboard by
  rendering it and checking the displayed values against the data
  ground truth, because existing validators check code and props
  but never the rendered claim — was taken as an idea only. No
  reference project's name, code, copy, structure or text is used.
  All code and copy in this tree were authored for this
  deliverable. In particular, no BoardUI name (beyond this
  nominative mention), Pro assets, copy or structure appears
  anywhere in this tree.
- **License:** MIT, complete standard text at repo root
  (`LICENSE`, Copyright (c) 2026 Ranadhir Ghosh), consistent with
  `pyproject.toml`.
- **Dependencies:** none. Python standard library only, at runtime
  and in the test/demo tooling in this tree. Chromium/Chrome is an
  external tool the user supplies, invoked as a subprocess; it is
  not vendored or redistributed (see `THIRD_PARTY_NOTICES.md`).
- **Assets:** none vendored. No third-party code, images, fonts or
  data in the tree; the demonstration fixtures are authored
  in-tree.
- **Secrets scan:** `validate.py` sweeps the exact tree on every
  run; 0 hits at build time (2026-12-06).
- **Pre-push integrity scan:** the portfolio's pre-push scan ran on
  the exact tree at build time; 0 candidate hits, 0 judged real.
- **Publication state at build time:** prepared for publication to
  the author's GitHub namespace as `ranadhir19/dashreckon`;
  publication proceeds only after `validate.py` is green and the
  agent-output eval gate for the GitHub channel clears (exit 0).
