# Changelog

## 7.1.0 - 2026-12-07

### Changed (1)

- Updated `binance-common` library to version `4.11.1`

## 7.0.0 - 2026-12-04

### Changed (6)

- Updated `binance-common` library to version `4.11.0`
- Modified response for `get_flexible_loan_liquidation_history()` (`GET /sapi/v2/loan/flexible/liquidation/history`):
  - `rows`.items: property `liquidationFeeCoin` added
  - `rows`.items: item property `liquidationFeeCoin` added

- Modified response field `rows`:
  - items: property `liquidationFeeCoin` added
  - items: item property `liquidationFeeCoin` added
  - affected events:
    - `getFlexibleLoanLiquidationHistoryResponse`

#### REST API

- Fixed `send_request()` and `send_signed_request()` raising `TypeError: 'function' object is not subscriptable`
- Added descriptions to response fields
  - affected methods:
    - `check_collateral_repay_rate()` (`GET /sapi/v2/loan/flexible/repay/rate`)
    - `flexible_loan_borrow()` (`POST /sapi/v2/loan/flexible/borrow`)
    - `get_flexible_loan_borrow_history()` (`GET /sapi/v2/loan/flexible/borrow/history`)
    - `get_flexible_loan_liquidation_history()` (`GET /sapi/v2/loan/flexible/liquidation/history`)
    - `get_flexible_loan_repayment_history()` (`GET /sapi/v2/loan/flexible/repay/history`)
- Added example values to the REST API model fields

## 6.4.0 - 2026-11-17

### Changed (1)

- Updated `binance-common` library to version `4.10.0`

## 6.3.0 - 2026-11-06

### Changed (1)

- Updated `binance-common` library to version `4.9.0`

## 6.2.0 - 2026-10-29

### Changed (3)

- Updated `binance-common` library to version `4.8.0`
- Updated Dependencies
- Added python version `3.15`

### Removed (1)

- Dropped support for Python `3.10` (minimum supported version is now `3.11`)

## 6.1.0 - 2026-10-23

### Changed (2)

- Updated `binance-common` library to version `4.7.0`
- Updated Dependencies

## 6.0.0 - 2026-10-22

### Changed (4)

- Removed response schema `getLoanRepaymentHistoryResponse`
- Removed response schema `getLoanLtvAdjustmentHistoryResponse`
- Removed response schema `getCryptoLoansIncomeHistoryResponse`
- Removed response schema `getLoanBorrowHistoryResponse`

### Removed (4)

- `get_crypto_loans_income_history()` (`GET /sapi/v1/loan/income`)
- `get_loan_borrow_history()` (`GET /sapi/v1/loan/borrow/history`)
- `get_loan_ltv_adjustment_history()` (`GET /sapi/v1/loan/ltv/adjustment/history`)
- `get_loan_repayment_history()` (`GET /sapi/v1/loan/repay/history`)

## 5.6.0 - 2026-10-15

### Changed (2)

- Updated `binance-common` library to version `4.6.0`
- Updated Dependencies

## 5.5.0 - 2026-10-06

### Changed (1)

- Updated `binance-common` library to version `4.5.1`

## 5.4.0 - 2026-09-23

### Changed (1)

- Updated `binance-common` library to version `4.5.0`

## 5.3.0 - 2026-09-02

### Changed (2)

- Updated `binance-common` library to version `4.4.0`
- Updated code generation templates.

## 5.2.0 - 2026-08-19

### Changed (1)

- Updated `binance-common` library to version `4.3.0`

## 5.1.0 - 2026-08-07

### Changed (2)

- Updated `binance-common` library to version `4.2.0`
- Updated Dependencies

## 5.0.0 - 2026-07-14

### Changed (4)

- Updated `binance-common` library to version `4.0.3`
- Modified parameter `direction`:
  - enum added: `ADDITIONAL`, `REDUCED`
  - affected methods:
    - `flexible_loan_adjust_ltv()` (`POST /sapi/v2/loan/flexible/adjust/ltv`)
- Modified parameter `repaymentType`:
  - enum added: `1`, `2`
  - affected methods:
    - `flexible_loan_repay()` (`POST /sapi/v2/loan/flexible/repay`)
- Modified parameter `type`:
  - enum added: `borrowIn`, `collateralSpent`, `repayAmount`, `collateralReturn`, `addCollateral`, `removeCollateral`, `collateralReturnAfterLiquidation`
  - affected methods:
    - `get_crypto_loans_income_history()` (`GET /sapi/v1/loan/income`)

### Removed (1)

- `check_collateral_repay_rate_stable_rate()` (`GET /sapi/v1/loan/repay/collateral/rate`)

## 4.10.0 - 2026-06-09

### Changed (2)

- Updated `binance-common` library to version `4.0.0`
- Updated `pyproject.toml` dependencies

## 4.9.0 - 2026-05-29

### Changed (1)

- Updated `binance-common` library to version `3.10.0`

## 4.8.0 - 2026-05-22

- Updated `binance-common` library to version `3.9.2`
- Updated `pyproject.toml` dependencies

## 4.7.0 - 2026-04-29

- Updated `binance-common` library to version `3.9.1`
- Updated `pyproject.toml` dependencies

## 4.6.0 - 2026-04-29

### Changed (1)

- Updated `binance-common` library to version `3.9.0`

## 4.5.0 - 2026-03-26

### Added (1)

- Added `py.typed` file to indicate that the package supports type hints.

### Changed (2)

- Updated `binance-common` library to version `3.8.0`
- Updated `tox` file

## 4.4.0 - 2026-03-16

### Changed (1)

- Updated `binance-common` library to version `3.7.0`

## 4.3.0 - 2026-02-11

### Changed (2)

- Updated `binance-common` library to version `3.6.0`
- Updated `pyproject.toml` dependencies

## 4.2.0 - 2026-01-29

### Changed (1)

- Updated `binance-common` library to version `3.5.0`

## 4.1.0 - 2026-01-23

### Changed (1)

- Updated `binance-common` library to version `3.4.1`

## 4.0.0 - 2026-01-13

### Added (1)

- `get_flexible_loan_interest_rate_history()` (`GET /sapi/v2/loan/interestRateHistory`)

### Changed (1)

- Updated `binance-common` library to version `3.4.0`

## 3.0.0 - 2025-12-22

### Changed (2)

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

## 2.0.0 - 2025-08-25

### Changed (5)

- Added parameter `collateralAmount`
  - affected methods:
    - `flexible_loan_borrow()` (`POST /sapi/v2/loan/flexible/borrow`)
- Added parameter `loanAmount`
  - affected methods:
    - `flexible_loan_borrow()` (`POST /sapi/v2/loan/flexible/borrow`)

- Modified response for `flexible_loan_repay()` method (`POST /sapi/v2/loan/flexible/repay`):

- Modified response for `get_flexible_loan_repayment_history()` method (`GET /sapi/v2/loan/flexible/repay/history`):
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
