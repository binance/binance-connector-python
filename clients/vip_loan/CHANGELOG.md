# Changelog

## 8.1.0 - 2026-12-07

### Changed (1)

- Updated `binance-common` library to version `4.11.1`

## 8.0.0 - 2026-12-04

### Changed (3)

- Updated `binance-common` library to version `4.11.0`

#### REST API

- Fixed `send_request()` and `send_signed_request()` raising `TypeError: 'function' object is not subscriptable`
- Added example values to the REST API model fields

## 7.10.0 - 2026-11-17

### Changed (1)

- Updated `binance-common` library to version `4.10.0`

## 7.9.0 - 2026-11-06

### Changed (1)

- Updated `binance-common` library to version `4.9.0`

## 7.8.0 - 2026-10-29

### Changed (3)

- Updated `binance-common` library to version `4.8.0`
- Updated Dependencies
- Added python version `3.15`

### Removed (1)

- Dropped support for Python `3.10` (minimum supported version is now `3.11`)

## 7.7.0 - 2026-10-23

### Changed (6)

- Updated `binance-common` library to version `4.7.0`
- Updated Dependencies

#### REST API

- Updated rate limit of `get_borrow_interest_rate()` (`GET /sapi/v1/loan/vip/request/interestRate`) from 5 requests per second to 1 request per second per account
- Updated rate limit of `query_application_status()` (`GET /sapi/v1/loan/vip/request/data`) from 5 requests per second to 1 request per second per account
- Updated rate limit of `vip_loan_borrow()` (`POST /sapi/v1/loan/vip/borrow`) from 1 request per 2 seconds to 1 request per second per account
- Added rate limit notes (1 request per second per account)
  - affected methods:
    - `get_vip_loan_interest_rate_history()` (`GET /sapi/v1/loan/vip/interestRateHistory`)
    - `get_vip_loan_repayment_history()` (`GET /sapi/v1/loan/vip/repay/history`)
    - `vip_loan_repay()` (`POST /sapi/v1/loan/vip/repay`)

## 7.6.0 - 2026-10-15

### Changed (2)

- Updated `binance-common` library to version `4.6.0`
- Updated Dependencies

## 7.5.1 - 2026-10-08

### Changed (2)

- Modified response for `get_vip_loan_repayment_history()` (`GET /sapi/v1/loan/vip/repay/history`):
  - `rows`.items: property `repayInterest` added
  - `rows`.items: property `repayPrincipal` added
  - `rows`.items: item property `repayInterest` added
  - `rows`.items: item property `repayPrincipal` added

- Modified response field `rows`:
  - items: property `repayInterest` added
  - items: property `repayPrincipal` added
  - items: item property `repayInterest` added
  - items: item property `repayPrincipal` added
  - affected events:
    - `getVIPLoanRepaymentHistoryResponse`

## 7.5.0 - 2026-10-06

### Changed (1)

- Updated `binance-common` library to version `4.5.1`

## 7.4.0 - 2026-09-23

### Changed (1)

- Updated `binance-common` library to version `4.5.0`

## 7.3.0 - 2026-09-02

### Changed (2)

- Updated `binance-common` library to version `4.4.0`
- Updated code generation templates.

## 7.2.0 - 2026-08-19

### Changed (1)

- Updated `binance-common` library to version `4.3.0`

## 7.1.0 - 2026-08-07

### Changed (2)

- Updated `binance-common` library to version `4.2.0`
- Updated Dependencies

## 7.0.0 - 2026-07-14

### Added (1)

- `get_vip_loan_repayment_history()` (`GET /sapi/v1/loan/vip/repay/history`)

### Changed (1)

- Updated `binance-common` library to version `4.0.3`

## 6.0.0 - 2026-06-29

### Added (2)

- `query_vip_loan_fixed_rate_market()` (`GET /sapi/v1/loan/vip/fixed/market`)
- `vip_loan_fixed_rate_borrow()` (`POST /sapi/v1/loan/vip/fixed/borrow`)

## 5.9.0 - 2026-06-09

### Changed (2)

- Updated `binance-common` library to version `4.0.0`
- Updated `pyproject.toml` dependencies

## 5.8.0 - 2026-05-29

### Changed (1)

- Updated `binance-common` library to version `3.10.0`

## 5.7.0 - 2026-05-22

- Updated `binance-common` library to version `3.9.2`
- Updated `pyproject.toml` dependencies

## 5.6.0 - 2026-04-29

- Updated `binance-common` library to version `3.9.1`
- Updated `pyproject.toml` dependencies

## 5.5.0 - 2026-04-29

### Changed (1)

- Updated `binance-common` library to version `3.9.0`

## 5.4.0 - 2026-03-26

### Added (1)

- Added `py.typed` file to indicate that the package supports type hints.

### Changed (2)

- Updated `binance-common` library to version `3.8.0`
- Updated `tox` file

## 5.3.0 - 2026-03-16

### Changed (1)

- Updated `binance-common` library to version `3.7.0`

## 5.2.0 - 2026-02-11

### Changed (2)

- Updated `binance-common` library to version `3.6.0`
- Updated `pyproject.toml` dependencies

## 5.1.0 - 2026-01-29

### Changed (1)

- Updated `binance-common` library to version `3.5.0`

## 5.0.0 - 2026-01-23

### Changed (2)

- Updated `binance-common` library to version `3.4.1`
- Modified response for `get_vip_loan_ongoing_orders()` (`GET /sapi/v1/loan/vip/ongoing/orders`):
  - `rows`.items: property `loanRate` added
  - `rows`.items: item property `loanRate` added

## 4.0.0 - 2026-01-13

### Added (2)

- `get_vip_loan_accrued_interest()` (`GET /sapi/v1/loan/vip/accruedInterest`)
- `get_vip_loan_interest_rate_history()` (`GET /sapi/v1/loan/vip/interestRateHistory`)

### Changed (1)

- Updated `binance-common` library to version `3.4.0`

## 3.0.0 - 2025-12-22

- Updated `binance-common` library to version `3.3.0`
- Add `Body` to Rest API request

## 2.3.0 - 2025-10-10

### Changed (1)

- Updated `binance-common` library to version `3.2.0`

## 2.2.0 - 2025-09-16

### Changed (1)

- Updated `binance-common` library to version `3.1.1`

## 2.1.0 - 2025-09-12

### Changed (1)

- Updated `binance-common` library to version `3.1.0`

## 2.0.0 - 2025-09-05

### Changed (2)

- Added parameter `loanTerm`
  - affected methods:
    - `vip_loan_borrow()` (`POST /sapi/v1/loan/vip/borrow`)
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
