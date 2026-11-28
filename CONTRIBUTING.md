# Contributing

Thank you for helping. Pressjet is a small codebase with a strict contract; these notes keep it that
way.

## Ground rules

- **The specification leads.** A change to what documents or requests may contain starts in
  `spec/` (JSON Schema, OpenAPI), then the engine, then every SDK, in the same pull request.
- **Deterministic and closed.** The same request must give the same bytes. Nothing may be fetched
  or read from disk while rendering. Every new property is validated against a closed set with
  bounds.
- **No silent behavior changes.** A change that alters output for existing documents needs a note
  in `CHANGELOG.md`.
- **Tests with the change.** Bug fixes come with a test that fails without the fix.

## Working on the engine and server

You need Docker, or Rust 1.92+.

```bash
cargo fmt --all
cargo clippy --workspace --all-targets -- -D warnings
cargo test --workspace
```

Without a local Rust toolchain:

```bash
docker run --rm -v "$PWD":/app -w /app rust:1.92-slim-bookworm cargo test --workspace
```

`scripts/build-binary.sh` builds a static binary and `scripts/test-server.sh` runs it with a test key
and the test signing certificate, for the SDK integration tests.

## Working on an SDK

Read [docs/sdk-design.md](docs/sdk-design.md); every SDK follows it. Each SDK's README lists its
commands. Integration tests run when `PRESSJET_TEST_URL` and `PRESSJET_TEST_API_KEY` are set:

```bash
scripts/test-server.sh 18080 &
export PRESSJET_TEST_URL=http://127.0.0.1:18080 PRESSJET_TEST_API_KEY=pj_sk_test_0123456789abcdef0123456789abcdef
```

## Pull requests

- One topic per pull request, with a description of the problem and how you checked the fix.
- Commit messages follow [Conventional Commits](https://www.conventionalcommits.org):
  `fix(engine): keep rows whole across page breaks`.
- CI must pass: formatting, lints, tests for the engine, server and all SDKs, and `cargo deny`.

## License of contributions

By contributing you agree that your contribution is licensed under the license of the part of the
repository it touches: FSL-1.1-ALv2 for `crates/`, Apache-2.0 for everything else (see
[docs/licensing.md](docs/licensing.md)).
