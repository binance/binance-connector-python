# Changelog

## 5.1.0 - 2026-12-07

### Changed (1)

- Updated `binance-common` library to version `4.11.1`

## 5.0.0 - 2026-12-04

### Changed (4)

- Updated `binance-common` library to version `4.11.0`

#### REST API

- Fixed `send_request()` and `send_signed_request()` raising `TypeError: 'function' object is not subscriptable`
- Added example values to the REST API model fields

#### WebSocket Streams

- Added example values to the WebSocket Streams model fields

## 4.10.0 - 2026-11-17

### Changed (1)

- Updated `binance-common` library to version `4.10.0`

## 4.9.0 - 2026-11-06

### Changed (1)

- Updated `binance-common` library to version `4.9.0`

## 4.8.0 - 2026-10-29

### Changed (3)

- Updated `binance-common` library to version `4.8.0`
- Updated Dependencies
- Added python version `3.15`

### Removed (1)

- Dropped support for Python `3.10` (minimum supported version is now `3.11`)

## 4.7.0 - 2026-10-23

### Changed (2)

- Updated `binance-common` library to version `4.7.0`
- Updated Dependencies

## 4.6.0 - 2026-10-15

### Changed (2)

- Updated `binance-common` library to version `4.6.0`
- Updated Dependencies

## 4.5.0 - 2026-10-06

### Changed (1)

- Updated `binance-common` library to version `4.5.1`

## 4.4.0 - 2026-09-23

### Changed (1)

- Updated `binance-common` library to version `4.5.0`

## 4.3.0 - 2026-09-02

### Changed (3)

- Updated `binance-common` library to version `4.4.0`
- Fixed `oneOf` response deserialization failing when a payload matches more than one schema.
- Updated code generation templates.

## 4.2.0 - 2026-08-19

### Changed (1)

- Updated `binance-common` library to version `4.3.0`

## 4.1.0 - 2026-08-07

### Changed (2)

- Updated `binance-common` library to version `4.2.0`
- Updated Dependencies

## 4.0.0 - 2026-07-30

### Changed (1)

- Updated `binance-common` library to version `4.1.0`

## 3.0.0 - 2026-07-28

### Changed (1)

#### WebSocket Streams

- Modified parameter `id`:
  - type `string` → `integer`
  - affected methods:
    - `all_book_ticker_stream()` (`!bookTicker` stream)
    - `all_mini_ticker_stream()` (`!miniTicker@arr` stream)
    - `all_ticker_stream()` (`!ticker@arr` stream)
    - `aggregate_trade_stream()` (`<symbol>@aggTrade` stream)
    - `book_ticker_stream()` (`<symbol>@bookTicker` stream)
    - `partial_depth_stream()` (`<symbol>@depth<levels>@<interval>` stream)
    - `full_depth_stream()` (`<symbol>@fulldepth@<interval>` stream)
    - `kline_stream()` (`<symbol>@kline_<interval>` stream)
    - `mini_ticker_stream()` (<`symbol>@miniTicker` stream)
    - `ticker_stream()` (`<symbol>@ticker` stream)
    - `trade_stream()` (`<symbol>@trade` stream)
    - `contract_kline_stream()` (`came@<contractAddress>@<chainId>@kline_<interval>` stream)
    - `all_tokens24h_ticker_stream()` (`came@allTokens@ticker24` stream)

## 2.0.0 - 2026-07-14

### Added (1)

#### REST API

- `full_depth()` (`GET /bapi/defi/v1/public/alpha-trade/fullDepth`)

### Changed (2)

- Updated `binance-common` library to version `4.0.3`

#### REST API

- Modified parameter `interval`:
  - enum added: `1s`, `15s`, `1m`, `3m`, `5m`, `15m`, `30m`, `1h`, `2h`, `4h`, `6h`, `8h`, `12h`, `1d`, `3d`, `1w`, `1M`
  - affected methods:
    - `klines()` (`GET /bapi/defi/v1/public/alpha-trade/klines`)
- Modified parameter `limit`:
  - enum added: `5`, `10`, `20`, `50`, `100`, `500`, `1000`
  - affected methods:
    - `full_depth()` (`GET /bapi/defi/v1/public/alpha-trade/fullDepth`)

## 1.9.0 - 2026-06-09

### Changed (2)

- Updated `binance-common` library to version `4.0.0`
- Updated `pyproject.toml` dependencies

## 1.8.0 - 2026-05-29

### Changed (1)

- Updated `binance-common` library to version `3.10.0`

## 1.7.0 - 2026-05-22

- Updated `binance-common` library to version `3.9.2`
- Updated `pyproject.toml` dependencies

## 1.6.0 - 2026-04-29

- Updated `binance-common` library to version `3.9.1`
- Updated `pyproject.toml` dependencies

## 1.5.0 - 2026-04-29

### Changed (1)

- Updated `binance-common` library to version `3.9.0`

## 1.4.0 - 2026-03-26

### Added (1)

- Added `py.typed` file to indicate that the package supports type hints.

### Changed (2)

- Updated `binance-common` library to version `3.8.0`
- Updated `tox` file

## 1.3.0 - 2026-03-16

### Changed (1)

- Updated `binance-common` library to version `3.7.0`

## 1.2.1 - 2026-02-25

### Changed (1)

- Updated `Klines_response` model to remove unused `KlinesResponseDataItemInner` struct

## 1.2.0 - 2026-02-11

### Changed (2)

- Updated `binance-common` library to version `3.6.0`
- Updated `pyproject.toml` dependencies

## 1.1.0 - 2026-01-29

### Changed (1)

- Updated `binance-common` library to version `3.5.0`

## 1.0.0 - 2026-01-23

- Initial release
