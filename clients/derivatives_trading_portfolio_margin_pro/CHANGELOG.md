# Changelog

## 11.1.0 - 2026-12-07

### Changed (2)

- Updated `binance-common` library to version `4.11.1`
- User data stream events now keep their event type `e`, available in `additional_properties` and in `to_dict()`

## 11.0.0 - 2026-12-04

### Changed (4)

- Updated `binance-common` library to version `4.11.0`

#### REST API

- Fixed `send_request()` and `send_signed_request()` raising `TypeError: 'function' object is not subscriptable`
- Added example values to the REST API model fields

#### WebSocket Streams

- Added example values to the WebSocket Streams model fields

## 10.0.0 - 2026-11-18

### Added (1)

#### REST API

- `get_portfolio_margin_tiered_collateral_rates()` (`GET /sapi/v2/portfolio/retail/collateralRate`)

### Changed (2)

#### REST API

- Deleted parameter `from`
  - affected methods:
    - `portfolio_margin_pro_bankruptcy_loan_repay()` (`POST /sapi/v1/portfolio/repay`)
    - `repay_futures_negative_balance()` (`POST /sapi/v1/portfolio/repay-futures-negative-balance`)
- Added response schema `getPortfolioMarginTieredCollateralRatesResponse`

## 9.4.0 - 2026-11-17

### Changed (1)

- Updated `binance-common` library to version `4.10.0`

## 9.3.0 - 2026-11-06

### Changed (1)

- Updated `binance-common` library to version `4.9.0`

## 9.2.0 - 2026-10-29

### Changed (3)

- Updated `binance-common` library to version `4.8.0`
- Updated Dependencies
- Added python version `3.15`

### Removed (1)

- Dropped support for Python `3.10` (minimum supported version is now `3.11`)

## 9.1.0 - 2026-10-23

### Changed (2)

- Updated `binance-common` library to version `4.7.0`
- Updated Dependencies

## 9.0.0 - 2026-10-22

### Changed (1)

#### REST API

- Deleted parameter `from`
  - affected methods:
    - `portfolio_margin_pro_bankruptcy_loan_repay()` (`POST /sapi/v1/portfolio/repay`)
    - `repay_futures_negative_balance()` (`POST /sapi/v1/portfolio/repay-futures-negative-balance`)

## 8.7.0 - 2026-10-15

### Changed (2)

#### REST API

- Added parameter `amount`
  - affected methods:
    - `fund_collection_by_asset()` (`POST /sapi/v1/portfolio/asset-collection`)
- Added parameter `futureType`
  - affected methods:
    - `fund_collection_by_asset()` (`POST /sapi/v1/portfolio/asset-collection`)

## 8.6.0 - 2026-10-15

### Changed (2)

- Updated `binance-common` library to version `4.6.0`
- Updated Dependencies

## 8.5.0 - 2026-10-06

### Changed (1)

- Updated `binance-common` library to version `4.5.1`

## 8.4.0 - 2026-09-23

### Changed (2)

- Updated `binance-common` library to version `4.5.0`
- Fixed user data stream event deserialization returning no match, or the wrong event, when several event schemas fit the payload: the event is now read from its `e` field.

## 8.3.1 - 2026-09-16

### Changed (2)

#### WebSocket Streams

- Modified response schema `UserDataStreamEventsResponse`:
  - oneOf modified

## 8.3.0 - 2026-09-02

### Changed (2)

- Updated `binance-common` library to version `4.4.0`
- Updated code generation templates.

## 8.2.0 - 2026-08-19

### Changed (1)

- Updated `binance-common` library to version `4.3.0`

## 8.1.0 - 2026-08-07

### Changed (2)

- Updated `binance-common` library to version `4.2.0`
- Updated Dependencies

## 8.0.0 - 2026-07-30

### Changed (1)

- Updated `binance-common` library to version `4.1.0`

## 7.0.0 - 2026-07-14

### Changed (7)

- Updated `binance-common` library to version `4.0.3`

#### REST API

- Modified parameter `asset`:
  - enum added: `LDUSDT`, `RWUSD`
  - affected methods:
    - `transfer_ldusdt_rwusd_for_portfolio_margin()` (`POST /sapi/v1/portfolio/earn-asset-transfer`)
- Modified parameter `auto_repay`:
  - enum added: `true`, `false`
  - affected methods:
    - `change_auto_repay_futures_status()` (`POST /sapi/v1/portfolio/repay-futures-switch`)
- Modified parameter `delta_enabled`:
  - enum added: `true`, `false`
  - affected methods:
    - `switch_delta_mode()` (`POST /sapi/v1/portfolio/delta-mode`)
- Modified parameter `from`:
  - enum added: `SPOT`, `MARGIN`
  - affected methods:
    - `portfolio_margin_pro_bankruptcy_loan_repay()` (`POST /sapi/v1/portfolio/repay`)
    - `repay_futures_negative_balance()` (`POST /sapi/v1/portfolio/repay-futures-negative-balance`)
- Modified parameter `transferSide`:
  - enum added: `TO_UM`, `FROM_UM`
  - affected methods:
    - `bnb_transfer()` (`POST /sapi/v1/portfolio/bnb-transfer`)
- Modified parameter `transfer_type`:
  - enum added: `EARN_TO_FUTURE`, `FUTURE_TO_EARN`
  - affected methods:
    - `get_transferable_earn_asset_balance_for_portfolio_margin()` (`GET /sapi/v1/portfolio/earn-asset-balance`)
    - `transfer_ldusdt_rwusd_for_portfolio_margin()` (`POST /sapi/v1/portfolio/earn-asset-transfer`)

## 6.5.0 - 2026-06-09

### Changed (2)

- Updated `binance-common` library to version `4.0.0`
- Updated `pyproject.toml` dependencies

## 6.4.0 - 2026-05-29

### Changed (1)

- Updated `binance-common` library to version `3.10.0`

## 6.3.0 - 2026-05-22

- Updated `binance-common` library to version `3.9.2`
- Updated `pyproject.toml` dependencies

## 6.2.0 - 2026-04-29

- Updated `binance-common` library to version `3.9.1`
- Updated `pyproject.toml` dependencies

## 6.1.0 - 2026-04-29

### Changed (1)

- Updated `binance-common` library to version `3.9.0`

## 6.0.0 - 2026-04-20

### Added (3)

#### REST API

- `delete_margin_call_level()` (`DELETE /sapi/v1/portfolio/margin-call-level`)
- `get_margin_call_level()` (`GET /sapi/v1/portfolio/margin-call-level`)
- `set_margin_call_level()` (`POST /sapi/v1/portfolio/margin-call-level`)

## 5.7.0 - 2026-03-26

### Added (1)

- Added `py.typed` file to indicate that the package supports type hints.

### Changed (2)

- Updated `binance-common` library to version `3.8.0`
- Updated `tox` file

## 5.6.0 - 2026-03-16

### Changed (1)

- Updated `binance-common` library to version `3.7.0`

## 5.5.0 - 2026-02-11

### Changed (2)

- Updated `binance-common` library to version `3.6.0`
- Updated `pyproject.toml` dependencies

## 5.4.0 - 2026-01-29

### Changed (1)

- Updated `binance-common` library to version `3.5.0`

## 5.3.0 - 2026-01-23

### Changed (1)

- Updated `binance-common` library to version `3.4.1`

## 5.2.0 - 2026-01-19

### Added (2)

#### REST API

- `get_delta_mode_status()` (`GET /sapi/v1/portfolio/delta-mode`)
- `switch_delta_mode()` (`POST /sapi/v1/portfolio/delta-mode`)

#### WebSocket Streams

### Changed (1)

- Updated `Subscribe` method in `websocket.py` to accept optional `stream_url` parameter.

## 5.1.0 - 2026-01-13

### Changed (1)

- Updated `binance-common` library to version `3.4.0`

## 5.0.0 - 2025-12-22

### Changed (2)

- Updated `binance-common` library to version `3.3.0`
- Add `Body` to Rest API request

## 4.0.0 - 2025-11-24

### Changed (1)

#### REST API

- Renamed `transfer_ldusdt_for_portfolio_margin()` to `transfer_ldusdt_rwusd_for_portfolio_margin()`.

## 3.0.0 - 2025-11-14

### Removed (2)

#### REST API

- `mint_bfusd_for_portfolio_margin()` (`POST /sapi/v1/portfolio/mint`)
- `redeem_bfusd_for_portfolio_margin()` (`POST /sapi/v1/portfolio/redeem`)

## 2.0.0 - 2025-10-10

### Changed (3)

- Updated `binance-common` library to version `3.2.0`

#### REST API

- Modified response for `mint_bfusd_for_portfolio_margin()` (`POST /sapi/v1/portfolio/mint`):
  - property `mintRate` added
  - property `rate` deleted

- Modified response for `redeem_bfusd_for_portfolio_margin()` (`POST /sapi/v1/portfolio/redeem`):
  - property `redeemRate` added
  - property `rate` deleted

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

### Changed (3)

- Standardized type hints for required parameters by replacing `default = None` annotations with `Union[..., None]`

#### WebSocket Streams

- Changed `list_subscribe` to return `dict` response
- Updated Websocket Streams response type to `RequestStreamHandle`

## 1.2.0 - 2025-08-07

### Changed (1)

- Updated `binance-common` library to version `1.2.0`

## 1.1.0 - 2025-08-06

### Changed (4)

- Updated `binance-common` library to version `1.1.0`
- Changed models responses to handle upper and lower case parameters
- Added python version `3.13`

#### WebSocket Streams

- Fixed`user_data`

## 1.0.0 - 2025-07-17

- Initial release
