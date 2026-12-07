# Changelog

## 7.1.0 - 2026-12-07

### Changed (1)

- Updated `binance-common` library to version `4.11.1`

## 7.0.0 - 2026-12-04

### Changed (5)

- Updated `binance-common` library to version `4.11.0`

#### REST API

- Fixed `send_request()` and `send_signed_request()` raising `TypeError: 'function' object is not subscriptable`
- Modified response for `fiat_withdraw()` (`POST /sapi/v2/fiat/withdraw`):
  - `data` now uses the new `FiatWithdrawResponseData` model instead of `DepositResponseData` (same fields)
- Added descriptions to response fields
  - affected methods:
    - `deposit()` (`POST /sapi/v1/fiat/deposit`)
    - `get_fiat_deposit_withdraw_history()` (`GET /sapi/v1/fiat/orders`)
    - `get_fiat_payments_history()` (`GET /sapi/v1/fiat/payments`)
    - `get_order_detail()` (`GET /sapi/v1/fiat/get-order-detail`)
- Added example values to the REST API model fields

## 6.10.0 - 2026-11-17

### Changed (1)

- Updated `binance-common` library to version `4.10.0`

## 6.9.0 - 2026-11-06

### Changed (1)

- Updated `binance-common` library to version `4.9.0`

## 6.8.0 - 2026-10-29

### Changed (3)

- Updated `binance-common` library to version `4.8.0`
- Updated Dependencies
- Added python version `3.15`

### Removed (1)

- Dropped support for Python `3.10` (minimum supported version is now `3.11`)

## 6.7.0 - 2026-10-23

### Changed (2)

- Updated `binance-common` library to version `4.7.0`
- Updated Dependencies

## 6.6.0 - 2026-10-15

### Changed (2)

- Updated `binance-common` library to version `4.6.0`
- Updated Dependencies

## 6.5.0 - 2026-10-06

### Changed (1)

- Updated `binance-common` library to version `4.5.1`

## 6.4.0 - 2026-09-23

### Changed (1)

- Updated `binance-common` library to version `4.5.0`

## 6.3.0 - 2026-09-02

### Changed (2)

- Updated `binance-common` library to version `4.4.0`
- Updated code generation templates.

## 6.2.0 - 2026-08-19

### Changed (1)

- Updated `binance-common` library to version `4.3.0`

## 6.1.0 - 2026-08-07

### Changed (2)

- Updated `binance-common` library to version `4.2.0`
- Updated Dependencies

## 6.0.0 - 2026-07-14

- Update descriptions and examples.
- Updated `binance-common` library to version `4.0.3`

## 5.10.0 - 2026-06-09

### Changed (2)

- Updated `binance-common` library to version `4.0.0`
- Updated `pyproject.toml` dependencies

## 5.9.0 - 2026-05-29

### Changed (1)

- Updated `binance-common` library to version `3.10.0`

## 5.8.0 - 2026-05-22

- Updated `binance-common` library to version `3.9.2`
- Updated `pyproject.toml` dependencies

## 5.7.0 - 2026-04-29

- Updated `binance-common` library to version `3.9.1`
- Updated `pyproject.toml` dependencies

## 5.6.0 - 2026-04-29

### Changed (1)

- Updated `binance-common` library to version `3.9.0`

## 5.5.0 - 2026-03-26

### Added (1)

- Added `py.typed` file to indicate that the package supports type hints.

### Changed (2)

- Updated `binance-common` library to version `3.8.0`
- Updated `tox` file

## 5.4.0 - 2026-03-16

### Changed (1)

- Updated `binance-common` library to version `3.7.0`

## 5.3.0 - 2026-02-11

### Changed (2)

- Updated `binance-common` library to version `3.6.0`
- Updated `pyproject.toml` dependencies

## 5.2.0 - 2026-01-29

### Changed (1)

- Updated `binance-common` library to version `3.5.0`

## 5.1.0 - 2026-01-23

### Changed (1)

- Updated `binance-common` library to version `3.4.1`

## 5.0.0 - 2025-01-13

### Changed (1)

- Updated `binance-common` library to version `3.4.0`

### Removed (2)

- `fiat_withdraw()` (`GET /sapi/v2/fiat/withdraw`)
- `get_order_detail()` (`GET /sapi/v1/fiat/get-order-detail`)

## 4.0.0 - 2025-12-22

### Changed (2)

- Updated `binance-common` library to version `3.3.0`
- Add `Body` to Rest API request

## 3.0.0 - 2025-11-24

### Removed (2)

- `fiat_withdraw()` (`GET /sapi/v2/fiat/withdraw`)
- `get_order_detail()` (`GET /sapi/v1/fiat/get-order-detail`)

## 2.0.0 - 2025-11-14

### Added (2)

- `fiat_withdraw()` (`GET /sapi/v2/fiat/withdraw`)
- `get_order_detail()` (`GET /sapi/v1/fiat/get-order-detail`)

## 1.7.0 - 2025-10-10

### Changed (1)

- Updated `binance-common` library to version `3.2.0`

## 1.6.0 - 2025-09-16

### Changed (1)

- Updated `binance-common` library to version `3.1.1`

## 1.5.0 - 2025-09-12

### Changed (1)

- Updated `binance-common` library to version `3.1.0`

## 1.4.0 - 2025-09-05

### Changed (1)

- Updated `binance-common` library to version `3.0.0`

## 1.3.0 - 2025-08-22

### Changed (1)

- Standardized type hints for required parameters by replacing `default = None` annotations with `Union[..., None]`

## 1.2.0 - 2025-08-07

### Changed (1)

- Updated `binance-common` library to version `1.2.0`

## 1.1.0 - 2025-08-06

### Changed (2)

- Updated `binance-common` library to version `1.1.0`
- Added python version `3.13`

## 1.0.0 - 2025-07-17

- Initial release
