# Changelog

## 9.1.0 - 2026-12-07

### Changed (1)

- Updated `binance-common` library to version `4.11.1`

## 9.0.0 - 2026-12-04

### Changed (5)

- Updated `binance-common` library to version `4.11.0`

#### REST API

- Fixed `send_request()` and `send_signed_request()` raising `TypeError: 'function' object is not subscriptable`
- Updated description of `create_sub_account_api_key_v2()` (`POST /sapi/v2/sub-account/subAccountApi`)
- Updated description of `move_position_for_sub_account()` (`POST /sapi/v1/sub-account/futures/move-position`)
- Added example values to the REST API model fields

## 8.9.0 - 2026-11-17

### Changed (1)

- Updated `binance-common` library to version `4.10.0`

## 8.8.0 - 2026-11-06

### Changed (1)

- Updated `binance-common` library to version `4.9.0`

## 8.7.0 - 2026-10-29

### Changed (3)

- Updated `binance-common` library to version `4.8.0`
- Updated Dependencies
- Added python version `3.15`

### Removed (1)

- Dropped support for Python `3.10` (minimum supported version is now `3.11`)

## 8.6.0 - 2026-10-27

### Added (1)

- `create_sub_account_api_key_v2()` (`POST /sapi/v2/sub-account/subAccountApi`)

### Changed (9)

- Added parameter `canFixApiReading`
  - affected methods:
    - `create_sub_account_api_key()` (`POST /sapi/v1/sub-account/subAccountApi`)
    - `modify_sub_account_api_key_permission()` (`POST /sapi/v1/sub-account/subAccountApiPermission`)
- Added parameter `canFixApiTrading`
  - affected methods:
    - `create_sub_account_api_key()` (`POST /sapi/v1/sub-account/subAccountApi`)
    - `modify_sub_account_api_key_permission()` (`POST /sapi/v1/sub-account/subAccountApiPermission`)
- Modified response for `query_sub_account_api_key()` (`GET /sapi/v1/sub-account/subAccountApi`):
  - `rows`.items: property `canFixApiTrading` added
  - `rows`.items: property `canFixApiReading` added
  - `rows`.items: item property `canFixApiTrading` added
  - `rows`.items: item property `canFixApiReading` added

- Modified response for `create_sub_account_api_key()` (`POST /sapi/v1/sub-account/subAccountApi`):
  - property `canFixApiReading` added
  - property `canFixApiTrading` added

- Modified response for `modify_sub_account_api_key_permission()` (`POST /sapi/v1/sub-account/subAccountApiPermission`):
  - property `canFixApiReading` added
  - property `canFixApiTrading` added

- Added response field `canFixApiTrading`
  - affected events:
    - `createSubAccountApiKeyResponse`
    - `modifySubAccountApiKeyPermissionResponse`
- Added response field `canFixApiReading`
  - affected events:
    - `createSubAccountApiKeyResponse`
    - `modifySubAccountApiKeyPermissionResponse`
- Modified response field `rows`:
  - items: property `canFixApiReading` added
  - items: property `canFixApiTrading` added
  - items: item property `canFixApiReading` added
  - items: item property `canFixApiTrading` added
  - affected events:
    - `querySubAccountApiKeyResponse`
- Added response schema `createSubAccountApiKeyV2Response`

## 8.5.0 - 2026-10-23

### Changed (2)

- Updated `binance-common` library to version `4.7.0`
- Updated Dependencies

## 8.4.0 - 2026-10-15

### Changed (2)

- Updated `binance-common` library to version `4.6.0`
- Updated Dependencies

## 8.3.0 - 2026-10-06

### Changed (1)

- Updated `binance-common` library to version `4.5.1`

## 8.2.0 - 2026-09-23

### Changed (1)

- Updated `binance-common` library to version `4.5.0`

## 8.1.0 - 2026-09-02

### Changed (2)

- Updated `binance-common` library to version `4.4.0`
- Updated code generation templates.

## 8.0.0 - 2026-08-24

### Changed (4)

- Added parameter `productType`
  - affected methods:
    - `get_move_position_history_for_sub_account()` (`GET /sapi/v1/sub-account/futures/move-position`)
- Modified parameter `productType`:
  - enum added: `OPTION`
  - affected methods:
    - `move_position_for_sub_account()` (`POST /sapi/v1/sub-account/futures/move-position`)
- Modified response for `move_position_for_sub_account()` (`POST /sapi/v1/sub-account/futures/move-position`):
  - `movePositionOrders`.items.`positionSide`: nullable `false` → `true`
  - `movePositionOrders`.items.`positionSide`: nullable `false` → `true`

- Modified response field `movePositionOrders`:
  - items.`positionSide`: nullable `false` → `true`
  - items.`positionSide`: nullable `false` → `true`
  - affected events:
    - `movePositionForSubAccountResponse`

## 7.2.0 - 2026-08-19

### Changed (1)

- Updated `binance-common` library to version `4.3.0`

## 7.1.0 - 2026-08-07

### Changed (2)

- Updated `binance-common` library to version `4.2.0`
- Updated Dependencies

## 7.0.0 - 2026-07-30

### Changed (2)

- Updated `binance-common` library to version `4.1.0`
- Modified response for `query_sub_account_api_key()` (`GET /sapi/v1/sub-account/subAccountApi`):
  - property `rows` added
  - property `list` deleted

## 6.0.0 - 2026-07-14

### Added (4)

- `create_sub_account_api_key()` (`POST /sapi/v1/sub-account/subAccountApi`)
- `delete_sub_account_api_key()` (`DELETE /sapi/v1/sub-account/subAccountApi`)
- `modify_sub_account_api_key_permission()` (`POST /sapi/v1/sub-account/subAccountApiPermission`)
- `query_sub_account_api_key()` (`GET /sapi/v1/sub-account/subAccountApi`)

### Changed (7)

- Updated `binance-common` library to version `4.0.3`
- Modified parameter `fromAccountType`:
  - enum added: `SPOT`, `USDT_FUTURE`, `COIN_FUTURE`, `MARGIN`, `ISOLATED_MARGIN`
  - affected methods:
    - `universal_transfer()` (`POST /sapi/v1/sub-account/universalTransfer`)
- Modified parameter `productType`:
  - enum added: `UM`
  - affected methods:
    - `move_position_for_sub_account()` (`POST /sapi/v1/sub-account/futures/move-position`)
- Modified parameter `status`:
  - type `string` → `integer`
  - affected methods:
    - `add_ip_restriction_for_sub_account_api_key()` (`POST /sapi/v2/sub-account/subAccountApi/ipRestriction`)
- Modified parameter `toAccountType`:
  - enum added: `SPOT`, `USDT_FUTURE`, `COIN_FUTURE`, `MARGIN`, `ISOLATED_MARGIN`
  - affected methods:
    - `universal_transfer()` (`POST /sapi/v1/sub-account/universalTransfer`)
- Modified parameter `transferFunctionAccountType`:
  - enum added: `SPOT`, `MARGIN`, `ISOLATED_MARGIN`, `USDT_FUTURE`, `COIN_FUTURE`
  - affected methods:
    - `query_managed_sub_account_transfer_log_sub_account_trading()` (`GET /sapi/v1/managed-subaccount/query-trans-log`)
    - `query_managed_sub_account_transfer_log_master_account_investor()` (`GET /sapi/v1/managed-subaccount/queryTransLogForInvestor`)
    - `query_managed_sub_account_transfer_log_master_account_trading()` (`GET /sapi/v1/managed-subaccount/queryTransLogForTradeParent`)
- Modified parameter `type`:
  - enum added: `SPOT`, `MARGIN`, `FUTURES`
  - affected methods:
    - `query_managed_sub_account_snapshot()` (`GET /sapi/v1/managed-subaccount/accountSnapshot`)

## 5.0.0 - 2026-06-09

### Changed (3)

- Updated `binance-common` library to version `4.0.0`
- Updated `pyproject.toml` dependencies
- Added parameter `includeSource`
  - affected methods:
    - `get_sub_account_deposit_history()` (`GET /sapi/v1/capital/deposit/subHisrec`)

## 4.1.0 - 2026-05-29

### Changed (1)

- Updated `binance-common` library to version `3.10.0`

## 4.0.0 - 2026-05-11

### Changed (2)

- Updated `binance-common` library to version `3.9.2`
- Updated `pyproject.toml` dependencies

- Added parameter `rows`
  - affected methods:
    - `get_move_position_history_for_sub_account()` (`GET /sapi/v1/sub-account/futures/move-position`)
- Deleted parameter `row`
  - affected methods:
    - `get_move_position_history_for_sub_account()` (`GET /sapi/v1/sub-account/futures/move-position`)

## 3.8.0 - 2026-04-29

- Updated `binance-common` library to version `3.9.1`
- Updated `pyproject.toml` dependencies

## 3.7.0 - 2026-04-29

### Changed (1)

- Updated `binance-common` library to version `3.9.0`

## 3.6.0 - 2026-03-26

### Added (1)

- Added `py.typed` file to indicate that the package supports type hints.

### Changed (2)

- Updated `binance-common` library to version `3.8.0`
- Updated `tox` file

## 3.5.0 - 2026-03-16

### Changed (1)

- Updated `binance-common` library to version `3.7.0`

## 3.4.0 - 2026-02-11

### Changed (2)

- Updated `binance-common` library to version `3.6.0`
- Updated `pyproject.toml` dependencies
- Added parameter `limit`
  - affected methods:
    - `get_summary_of_sub_accounts_futures_account()` (`GET /sapi/v1/sub-account/futures/accountSummary`)
- Added parameter `page`
  - affected methods:
    - `get_summary_of_sub_accounts_futures_account()` (`GET /sapi/v1/sub-account/futures/accountSummary`)

## 3.3.0 - 2026-01-29

### Changed (1)

- Updated `binance-common` library to version `3.5.0`

## 3.2.0 - 2026-01-23

### Changed (1)

- Updated `binance-common` library to version `3.4.1`

## 3.1.0 - 2025-01-13

### Changed (1)

- Updated `binance-common` library to version `3.4.0`

## 3.0.0 - 2025-12-22

- Updated `binance-common` library to version `3.3.0`
- Add `Body` to Rest API request

## 2.1.0 - 2025-10-10

### Changed (2)

- Modified parameter `orderArgs`:
  - item property `symbol` added
  - item property `positionSide` added
  - item property `quantity` added
  - affected methods:
    - `move_position_for_sub_account()` (`POST /sapi/v1/sub-account/futures/move-position`)
- Updated `binance-common` library to version `3.2.0`

## 2.0.0 - 2025-09-24

### Changed (2)

- Modified parameter `email`:
  - required: `true` → `false`
  - affected methods:
    - `query_sub_account_transaction_statistics()` (`GET /sapi/v1/sub-account/transaction-statistics`)

- Add missing example field `order_args` to endpoint `POST /sapi/v1/sub-account/futures/move-position`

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
