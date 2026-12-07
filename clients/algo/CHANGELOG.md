# Changelog

## 4.1.0 - 2026-12-07

### Changed (1)

- Updated `binance-common` library to version `4.11.1`

## 4.0.1 - 2026-12-04

### Changed (1)

- Fixed the release of version `4.0.0`, which could not be published to PyPI because a previous, yanked release already used that version number. This version contains all the changes listed under `4.0.0`.

## 4.0.0 - 2026-12-04

### Changed (3)

- Updated `binance-common` library to version `4.11.0`

#### REST API

- Fixed `send_request()` and `send_signed_request()` raising `TypeError: 'function' object is not subscriptable`
- Added example values to the REST API model fields

## 3.12.0 - 2026-11-17

### Changed (1)

- Updated `binance-common` library to version `4.10.0`

## 3.11.0 - 2026-11-06

### Changed (1)

- Updated `binance-common` library to version `4.9.0`

## 3.10.0 - 2026-10-29

### Changed (3)

- Updated `binance-common` library to version `4.8.0`
- Updated Dependencies
- Added python version `3.15`

### Removed (1)

- Dropped support for Python `3.10` (minimum supported version is now `3.11`)

## 3.9.0 - 2026-10-23

### Changed (2)

- Updated `binance-common` library to version `4.7.0`
- Updated Dependencies

## 3.8.0 - 2026-10-15

### Changed (2)

- Updated `binance-common` library to version `4.6.0`
- Updated Dependencies

## 3.7.0 - 2026-10-12

### Added (1)

- `volume_participation()` (`POST /sapi/v1/algo/spot/newOrderVp`)

### Changed (4)

- Modified response for `query_historical_algo_orders_spot_algo()` (`GET /sapi/v1/algo/spot/historicalOrders`):
  - `orders`.items: property `duration` added
  - `orders`.items: item property `duration` added

- Modified response for `query_current_algo_open_orders_spot_algo()` (`GET /sapi/v1/algo/spot/openOrders`):
  - `orders`.items: property `duration` added
  - `orders`.items: item property `duration` added

- Modified response field `orders`:
  - items: property `duration` added
  - items: item property `duration` added
  - affected events:
    - `queryCurrentAlgoOpenOrdersSpotAlgoResponse`
    - `queryHistoricalAlgoOrdersSpotAlgoResponse`
- Added response schema `volumeParticipationResponse`

## 3.6.0 - 2026-10-06

### Changed (1)

- Updated `binance-common` library to version `4.5.1`

## 3.5.0 - 2026-09-23

### Changed (1)

- Updated `binance-common` library to version `4.5.0`

## 3.4.0 - 2026-09-02

### Changed (2)

- Updated `binance-common` library to version `4.4.0`
- Updated code generation templates.

## 3.3.0 - 2026-08-25

### Changed (2)

- Added parameter `clientAlgoId`
  - affected methods:
    - `cancel_algo_order_future_algo()` (`DELETE /sapi/v1/algo/futures/order`)
    - `cancel_algo_order_spot_algo()` (`DELETE /sapi/v1/algo/spot/order`)
- Modified parameter `algoId`:
  - required: `true` → `false`
  - affected methods:
    - `cancel_algo_order_future_algo()` (`DELETE /sapi/v1/algo/futures/order`)
    - `cancel_algo_order_spot_algo()` (`DELETE /sapi/v1/algo/spot/order`)

## 3.2.0 - 2026-08-19

### Changed (1)

- Updated `binance-common` library to version `4.3.0`

## 3.1.0 - 2026-08-07

### Changed (2)

- Updated `binance-common` library to version `4.2.0`
- Updated Dependencies

## 3.0.0 - 2026-07-14

### Changed (5)

- Updated `binance-common` library to version `4.0.3`
- Modified parameter `positionSide`:
  - enum added: `BOTH`, `LONG`, `SHORT`
  - affected methods:
    - `time_weighted_average_price_future_algo()` (`POST /sapi/v1/algo/futures/newOrderTwap`)
    - `volume_participation_future_algo()` (`POST /sapi/v1/algo/futures/newOrderVp`)
- Modified parameter `side`:
  - enum added: `BUY`, `SELL`
  - affected methods:
    - `query_historical_algo_orders_future_algo()` (`GET /sapi/v1/algo/futures/historicalOrders`)
    - `time_weighted_average_price_future_algo()` (`POST /sapi/v1/algo/futures/newOrderTwap`)
    - `volume_participation_future_algo()` (`POST /sapi/v1/algo/futures/newOrderVp`)
    - `query_historical_algo_orders_spot_algo()` (`GET /sapi/v1/algo/spot/historicalOrders`)
    - `time_weighted_average_price_spot_algo()` (`POST /sapi/v1/algo/spot/newOrderTwap`)
- Modified parameter `urgency`:
  - enum added: `LOW`, `MEDIUM`, `HIGH`
  - affected methods:
    - `volume_participation_future_algo()` (`POST /sapi/v1/algo/futures/newOrderVp`)

## 2.11.0 - 2026-06-09

### Changed (2)

- Updated `binance-common` library to version `4.0.0`
- Updated `pyproject.toml` dependencies

## 2.10.0 - 2026-05-29

### Changed (1)

- Updated `binance-common` library to version `3.10.0`

## 2.9.0 - 2026-05-22

- Updated `binance-common` library to version `3.9.2`
- Updated `pyproject.toml` dependencies

## 2.8.0 - 2026-04-29

- Updated `binance-common` library to version `3.9.1`
- Updated `pyproject.toml` dependencies

## 2.7.0 - 2026-04-29

### Changed (1)

- Updated `binance-common` library to version `3.9.0`

## 2.6.0 - 2026-03-26

### Added (1)

- Added `py.typed` file to indicate that the package supports type hints.

### Changed (2)

- Updated `binance-common` library to version `3.8.0`
- Updated `tox` file

## 2.5.0 - 2026-03-16

### Changed (1)

- Updated `binance-common` library to version `3.7.0`

## 2.4.0 - 2026-02-11

### Changed (2)

- Updated `binance-common` library to version `3.6.0`
- Updated `pyproject.toml` dependencies

## 2.3.0 - 2026-01-29

### Changed (1)

- Updated `binance-common` library to version `3.5.0`

## 2.2.0 - 2026-01-23

### Changed (1)

- Updated `binance-common` library to version `3.4.1`

## 2.1.0 - 2026-01-13

### Changed (1)

- Updated `binance-common` library to version `3.4.0`

## 2.0.0 - 2025-12-22

### Changed (2)

- Updated `binance-common` library to version `3.3.0`
- Add `Body` to Rest API request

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
