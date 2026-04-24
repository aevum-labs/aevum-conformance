# Aevum Conformance Suite

The normative conformance test suite for the Aevum protocol.

## Six Conformance Layers

| Layer | What it tests |
|---|---|
| Layer 1 — Wire Format | OutputEnvelope, AuditEvent, Manifest encoding |
| Layer 2 (Semantic) — Function Behavior | Golden fixtures for all five functions |
| Layer 2 (HTTP) — HTTP API | Golden fixtures for aevum-server endpoints |
| Layer 3 — Invariants | Property-based: append-only, replay determinism, atomicity, policy bypass |
| Layer 4 — Policy | OPA/Cedar decision routing |
| Layer 5 — Agent | State machine transitions |

## Running

    uv run pytest                         # all layers
    uv run python runner/run_conformance.py  # full report

## Specification

https://github.com/aevum-labs/aevum-spec/blob/main/spec/13-conformance.md

## License

Apache-2.0
