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

**Status:** the repository currently has a basic local CUDL module resolver
and dependency-first ordering. Full stack identification, third-party package resolution, and complete
multi-host PICKER bundle generation are proposed work. Host-aware native
script selection is implemented through `cudl picker`; repeat `--host` to preview separate outputs for multiple hosts. Unknown script languages are preserved in source/IR, excluded from selections and reported as warnings.

## Current status

The repository has completed the core CUDL v1.0.0-rc.1 readiness integration
on `main`: the indentation-first parser and normative syntax contract,
versioned validated IR, semantic checks, source-aware diagnostics, CLI,
package metadata, canonical example checks, and the supported TypeScript React
adapter's conformance/security test suite are present. The React adapter is a
bounded prototype/conformance surface, not a production UI runtime.

The executable v1 surface remains deliberately limited. Consult
`docs/CANONICAL-SYNTAX.md` for normative syntax and
`docs/EXAMPLE-CONFORMANCE.md` for the exact checks applied to each example.
The React adapter supports only its documented IR subset. TIME evaluation is
experimental and numeric-only; host frame delivery, event dispatch and
production playback adapters are not part of this release candidate.

CUDL v1 does not provide Python, Java, C or C++ adapters, arbitrary native-code
execution, general-purpose control-flow statements, collection literals,
third-party dependency installation, or full multi-host bundle generation.
Do not infer support from proposed architecture documents or host names in
examples. Unsupported syntax and adapter capabilities must remain explicit
and diagnostic.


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
intended direction; consult implementation tests and release notes for
currently executable features.
