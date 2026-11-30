# CUDL 1.0.0-rc.1 — release candidate notes

**Status:** prepared on the development PR branch for review. This is not a production release, package publication, or Git tag.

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

- Development PR: https://github.com/Harry-Jees/CUDL/pull/22
- CI: https://github.com/Harry-Jees/CUDL/actions/runs/46376077546 — passed.
- The workflow ran Python tests, built source and wheel distributions, installed the wheel into a clean virtual environment, smoke-tested the installed CLI against canonical examples, built/tested the React adapter, installed Chromium, and ran the real-browser smoke test.
- The branch includes deterministic IR serialization and round-trip coverage for a canonical layout fragment.

## Known limitations

The React adapter remains a prototype/conformance renderer, not a production UI runtime or automatic `.cudl` bundler. The host supplies CUDL IR and owns application startup, routing, state, lifecycle and bundling.

Not implemented by this candidate: native CUDL function execution, computed expressions/arithmetic, button event actions, defaults/slots/cross-module component bundling, import-driven runtime resolution, themes, responsive layout, motion, and automatic Vite conversion from `.cudl` to IR. SCRIPTS and TIME are not automatically executed by the React adapter.

The candidate package version is `1.0.0rc1` (PEP 440). The React adapter package remains private and separately versioned. No package has been published and no tag has been created.

## Release decision

This is a review candidate only. Review the normative grammar, adapter conformance boundary, package metadata/license/dependency compatibility, and all known limitations before approving a final v1 release. Do not interpret this document as a claim that unsupported runtime features are implemented.