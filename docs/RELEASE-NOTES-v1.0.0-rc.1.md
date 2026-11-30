# CUDL 1.0.0-rc.1 — release candidate notes

**Status:** merged to `main` on 2026-11-30 as a review candidate. This is not a production release, package publication, or Git tag.

## Candidate scope

CUDL (Creative Unified Design Language) 1.0.0-rc.1 consolidates the current indentation-first language contract and the implemented Python core / React IR adapter boundary.

- Four-space indentation; indentation closes nested blocks.
- `##` comments and `#name = value` assignments/references.
- `@name` function declarations/calls in the documented syntax subset.
- Canonical opening layout tags such as `<page Home>`; no closing tags or inline `name=value` tag attributes.
- Versioned CUDL IR v1 with semantic validation and deterministic serialization.
- Python CLI for checking source and emitting IR/application bundles.
- React adapter consumes validated IR and supports the documented renderer subset.

## Verification evidence

- Development PR: https://github.com/Harry-Jees/CUDL/pull/22 (merged to `main`).
- PR verification: https://github.com/Harry-Jees/CUDL/actions/runs/46378370475 — passed.
- Main merge verification: https://github.com/Harry-Jees/CUDL/actions/runs/46384484657 — passed.
- The workflow runs Python tests, builds source and wheel distributions, installs the wheel into a clean virtual environment, smoke-tests the installed CLI against canonical examples, builds/tests the React adapter, installs Chromium, and runs the real-browser smoke test.
- The branch includes deterministic IR serialization and round-trip coverage for a canonical layout fragment.

## Known limitations

The React adapter remains a prototype/conformance renderer, not a production UI runtime or automatic `.cudl` bundler. The host supplies CUDL IR and owns application startup, routing, state, lifecycle and bundling.

Not implemented by this candidate: native CUDL function execution, computed expressions/arithmetic, button event actions, defaults/slots/cross-module component bundling, import-driven runtime resolution, themes, responsive layout, motion, and automatic Vite conversion from `.cudl` to IR. SCRIPTS and TIME are not automatically executed by the React adapter.

The candidate package version is `1.0.0rc1` (PEP 440). The React adapter package remains private and separately versioned. No package has been published and no tag has been created.

## Release decision

This remains a review candidate, not a final v1 release. The living [release-readiness checklist](V1-RELEASE-READINESS.md) still contains open acceptance gates for grammar-wide conformance, end-to-end CLI output, source-span and resource-limit coverage, clean-checkout verification, and package/dependency/license review. Do not interpret the merge or passing CI as completion of those unchecked gates, or as a claim that unsupported runtime features are implemented.
