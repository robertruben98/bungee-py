# Changelog

All notable changes to this project are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - 2026-06-22

### Added

- Initial release targeting the current, keyless Bungee API
  (`https://public-backend.bungee.exchange/api/v1`), the successor to Socket.
- Synchronous `BungeeClient` and asynchronous `AsyncBungeeClient` on `httpx`.
- Typed pydantic v2 models with `extra="allow"` for forward compatibility.
- Endpoints: `get_tokens`, `get_supported_chains`, `get_quote` (auto + manual
  routes), `build_tx`, and `get_status`.
- `poll_status` helper that polls a transfer to a terminal state. Terminality
  and success are driven by the integer `bungeeStatusCode`
  (`FULFILLED`/`SETTLED` = success; `EXPIRED`/`CANCELLED`/`REFUND_PENDING`/
  `REFUNDED` = unsuccessful) — not the `destinationData.status` string, which
  only ever reports `PENDING`/`COMPLETED`. `BridgeStatus.is_terminal()` and
  `is_success()` expose this.
- `BungeeError` / `BungeeAPIError` exception hierarchy, including handling of the
  per-IP rate-limit response (`HTTP 429`).
- `ChainId` and `BungeeStatusCode` enums and the `NATIVE_TOKEN_ADDRESS` sentinel.
- `py.typed` marker, respx-mocked unit tests, and live integration tests.

[Unreleased]: https://github.com/robertruben98/bungee-py/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/robertruben98/bungee-py/releases/tag/v0.1.0
