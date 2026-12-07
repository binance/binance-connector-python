# Changelog

## 3.1.0 - 2026-12-07

### Changed (1)

- Updated `binance-common` library to version `4.11.1`

## 3.0.0 - 2026-12-04

### Changed (4)

- Updated `binance-common` library to version `4.11.0`

#### REST API

- Fixed `send_request()` and `send_signed_request()` raising `TypeError: 'function' object is not subscriptable`
- Modified response for `bstocks_corporate_action_records()` (`GET /sapi/v1/bstocks/corp-action/history`):
  - `items` now uses the new `BstocksCorporateActionRecordsResponseItemsInner` model instead of `CorporateActionRecordsResponseItemsInner` (same fields)
- Updated description of `bstocks_corporate_action_records()` (`GET /sapi/v1/bstocks/corp-action/history`)

## 2.0.0 - 2026-11-27

### Added (2)

#### REST API

- `bstocks_corporate_action_records()` (`GET /sapi/v1/bstocks/corp-action/history`)
- `corporate_action_records()` (`GET /sapi/v1/equity/corp-action/history`)

### Removed (2)

#### REST API

- `bstocks_corporate_action_records()` (`GET /sapi/v1/bstocks/corp-action`)
- `corporate_action_records()` (`GET /sapi/v1/equity/corp-action`)

## 1.11.0 - 2026-11-26

### Added (2)

#### REST API

- `bstocks_corporate_action_records()` (`GET /sapi/v1/bstocks/corp-action`)
- `corporate_action_records()` (`GET /sapi/v1/equity/corp-action`)

### Changed (2)

#### REST API

- Added response schema `bstocksCorporateActionRecordsResponse`
- Added response schema `corporateActionRecordsResponse`

## 1.10.0 - 2026-11-24

### Changed (7)

#### REST API

- Added parameter `tokenizedAssetSettleWalletType`
  - affected methods:
    - `place_equity_order()` (`POST /sapi/v1/equity/order/place`)
    - `tokenized_mint()` (`POST /sapi/v1/equity/tokenized/mint`)
    - `tokenized_redeem()` (`POST /sapi/v1/equity/tokenized/redeem`)
- Modified response for `tokenized_convert_status()` (`GET /sapi/v1/equity/tokenized/convert-status`):
  - property `tokenizedAssetSettleWalletType` added

- Modified response for `tokenized_convert_history()` (`GET /sapi/v1/equity/tokenized/history`):
  - `rows`.items: property `tokenizedAssetSettleWalletType` added
  - `rows`.items: item property `tokenizedAssetSettleWalletType` added

- Modified response for `tokenized_mint()` (`POST /sapi/v1/equity/tokenized/mint`):
  - property `tokenizedAssetSettleWalletType` added

- Modified response for `tokenized_redeem()` (`POST /sapi/v1/equity/tokenized/redeem`):
  - property `tokenizedAssetSettleWalletType` added

- Added response field `tokenizedAssetSettleWalletType`
  - affected events:
    - `tokenizedConvertStatusResponse`
    - `tokenizedMintResponse`
    - `tokenizedRedeemResponse`
- Modified response field `rows`:
  - items: property `tokenizedAssetSettleWalletType` added
  - items: item property `tokenizedAssetSettleWalletType` added
  - affected events:
    - `tokenizedConvertHistoryResponse`

## 1.9.0 - 2026-11-17

### Changed (1)

- Updated `binance-common` library to version `4.10.0`

## 1.8.1 - 2026-11-12

### Changed (2)

#### WebSocket Streams

- Modified response for `price_stream()` (`price` stream):
  - `rates`.items: property `lrc` added
  - `rates`.items: property `prc` added
  - `rates`.items: item property `lrc` added
  - `rates`.items: item property `prc` added

- Modified response field `rates`:
  - items: property `prc` added
  - items: property `lrc` added
  - items: item property `prc` added
  - items: item property `lrc` added
  - affected events:
    - `priceStreamResponse`

## 1.8.0 - 2026-11-06

### Changed (1)

- Updated `binance-common` library to version `4.9.0`

## 1.7.0 - 2026-10-29

### Changed (3)

- Updated `binance-common` library to version `4.8.0`
- Updated Dependencies
- Added python version `3.15`

### Removed (1)

- Dropped support for Python `3.10` (minimum supported version is now `3.11`)

## 1.6.0 - 2026-10-23

### Changed (3)

- Updated `binance-common` library to version `4.7.0`
- Fixed WebSocket Streams names being converted to lowercase: the case of stream names is now kept
- Updated Dependencies

## 1.5.0 - 2026-10-15

### Changed (2)

- Updated `binance-common` library to version `4.6.0`
- Updated Dependencies

## 1.4.0 - 2026-10-06

### Changed (1)

- Updated `binance-common` library to version `4.5.1`

## 1.3.0 - 2026-09-23

### Changed (1)

- Updated `binance-common` library to version `4.5.0`

## 1.2.0 - 2026-09-02

### Changed (2)

- Updated `binance-common` library to version `4.4.0`
- Updated code generation templates.

## 1.1.0 - 2026-08-31

- Updated `pyproject.toml` dependencies

## 1.0.0 - 2026-08-19

- Initial release
