# CUDL

**Creative Unified Design Language** is an embeddable, cross-language design language
for describing application configuration, reusable components, pages, program
logic, and time-based experiences inside existing applications.

CUDL does not replace the host application or its runtime. A host project such
as React, Python, Java, or C integrates CUDL through compatible adapters. The
host remains responsible for application execution and lifecycle.

## Five core parts

A CUDL application is organized into five sections:

- `GUIDE` — project configuration, targets, dependencies, tokens, and shared rules.
- `KIT` — reusable components, themes, widgets, styles, and integrations.
- `PAGES` — screens, page structure, layout, navigation, and interactions.
- `SCRIPTS` — variables, functions, expressions, application logic, and host-language integration.
- `TIME` — timelines, scenes, tracks, keyframes, animation, sequencing, and temporal events.

The full syntax and architecture proposal, including a complete five-part
single-page example and the portable TIME model, is documented in
[`docs/five-part-language-spec.md`](docs/five-part-language-spec.md).
The normative v1 punctuation, indentation, value and conformance decisions
are recorded in [`docs/CANONICAL-SYNTAX.md`](docs/CANONICAL-SYNTAX.md).

## Syntax direction

CUDL is indentation-first and dynamically typed. It uses `#` for variables,
`##` for comments, `@` for functions, and angle-bracket tags only for visual
layout/design. Indentation closes blocks; square brackets are reserved for
hash-path indexing. Ordinary text does not need quotes.

```cudl
SCRIPTS
    ## A small example
    #name = Harry

    @greet #person
        print Hello #person

    @greet #name

PAGES
    <page Home>
        <column>
            <title Welcome to CUDL>
            <button Get Started>
```

## Toolchain architecture

CUDL's planned host-integration toolchain has two cooperating services:

- **INDERMOS** — Intelligent Dependency Resolver and Module Ordering System.
  It identifies the host stack, resolves local and external dependencies,
  orders modules, checks adapter compatibility and reports actionable errors.
- **PICKER** — Platform Intelligent CUDL Kit Exchange Router. The
  `cudl_picker` package selects compatible KIT components and native script
  blocks for the host stack, then prepares a portable, native-convertible
  bundle.

They are toolchain services, not extra language sections or source keywords.
INDERMOS supplies the resolved host profile and dependency plan; PICKER uses
those results to filter and package content. Their architecture, proposed APIs,
safety boundaries and implementation stages are specified in
[`docs/indermos-picker-toolchain.md`](docs/indermos-picker-toolchain.md).

**Status:** the repository contains a v1.0.0-rc.1 review candidate merged to
`main`; it is not a published release or Git tag. The Python parser, compiler,
IR and CLI are the supported core. The React adapter is a prototype and
conformance surface, not a production UI runtime. Full stack identification,
third-party package resolution, and complete multi-host PICKER bundle
generation remain proposed work. Host-aware native script selection is
implemented through `cudl picker`; repeat `--host` to preview separate
outputs for multiple hosts. Unknown script languages are preserved in
source/IR, excluded from selections and reported as warnings.

## Current status

The v1.0.0-rc.1 candidate consolidates the current indentation-first language
contract and the implemented Python core / React IR adapter boundary. The
five-part bundle validator accepts sections in any order and normalizes
application IR. A pure device-aware KIT route selector and `cudl routes`
preview command are implemented. An experimental numeric TIME compiler and
deterministic evaluator support bounded timeline, scene, track, keyframe,
interpolation and playback-mode semantics; host rendering, event dispatch,
non-numeric interpolation and production TIME adapters remain in development.

The reference runtime supports a bounded subset of dynamic assignments,
safe expressions, hash-path indexing, function calls, return values, and text
interpolation. It does not execute arbitrary host-language blocks. Native
Python, JavaScript, Java and C/C++ execution, general-purpose control flow,
a CUDL-owned garbage collector and full JSON block interoperability are not
currently implemented.

The React adapter consumes validated IR and supports the documented renderer
subset. The host supplies IR and owns application startup, routing, state,
lifecycle and bundling. It does not provide a complete event system,
responsive/theme runtime, or automatic `.cudl` application bundler.

## Example conformance

The checked-in examples and their validation levels are documented in [docs/EXAMPLE-CONFORMANCE.md](docs/EXAMPLE-CONFORMANCE.md). CI parses the fragment and integration specimen, and compiles the canonical five-part bundle.

## Development

Requires Python 3.10 or newer.

```bash
python -m pip install -e ".[dev]"
cudl check examples/hello.cudl
cudl parse examples/hello.cudl
cudl run examples/hello.cudl
cudl bundle examples/five-part-welcome.cudl
cudl routes examples/hello-react-python.cudl --component Navigation --platform android --device phone
cudl picker examples/hello-react-python.cudl --host react
cudl picker examples/hello-react-python.cudl --host react --host python
pytest
```

## Design principles

- Indentation defines native CUDL blocks.
- Beginner-friendly syntax with a small, consistent set of symbols.
- Dynamic values and explicit hash-prefixed variable references.
- A framework-neutral, versioned intermediate representation.
- Portable semantics with host-specific adapters.
- Unsupported or malformed syntax produces clear diagnostics.
- Parsing and planning must not execute native code or install dependencies.
- Features are only described as implemented when parser, IR, runtime or
  adapter, tests, documentation, and CI agree.

CUDL is an evolving language. The five-part specification describes the
intended direction; consult the canonical syntax contract, release notes and
implementation-status tables for the exact v1 candidate boundary.
