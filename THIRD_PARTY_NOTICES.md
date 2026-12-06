# Third-party notices — dashreckon

dashreckon vendors no third-party code, assets, fonts or data.
Everything in this tree was authored for this deliverable.

- **Python standard library** (PSF License): the only runtime
  dependency. The package declares zero third-party runtime
  dependencies in `pyproject.toml`, at runtime and in the test/demo
  tooling in this tree.
- **Chromium / Chrome** (BSD-style Chromium license): an external
  tool the user supplies, invoked as a subprocess to render
  dashboards and capture screenshots. It is not bundled, vendored
  or redistributed by this project; dashreckon locates an existing
  installation (see the README's Install section).
- **Dashboard component references**: the fixture dashboards are
  original, self-contained HTML written for this project in the
  visual idiom of MIT/Apache-licensed dashboard component libraries
  (stat cards, tables, SVG charts with data labels). Component
  library names are referenced nominatively in documentation only;
  no third-party component code, assets, copy or structure is used.
  BoardUI is named only nominatively, in the compliance record;
  none of its name (beyond that mention), assets, copy or structure
  appears anywhere in this tree.
