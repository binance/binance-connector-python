# Changelog

## 2.1.0 - 2026-12-07

### Changed (1)

- Updated `binance-common` library to version `4.11.1`

## 2.0.0 - 2026-12-04

### Changed (2)

- Updated `binance-common` library to version `4.11.0`

#### WebSocket Streams

- Added example values to the WebSocket Streams model fields

## 1.4.0 - 2026-11-17

### Changed (1)

- Updated `binance-common` library to version `4.10.0`

## 1.3.0 - 2026-11-06

### Changed (1)

- Updated `binance-common` library to version `4.9.0`

## 1.2.0 - 2026-10-29

### Changed (3)

- Updated `binance-common` library to version `4.8.0`
- Updated Dependencies
- Added python version `3.15`

### Removed (1)

- Dropped support for Python `3.10` (minimum supported version is now `3.11`)

## 1.1.0 - 2026-10-23

### Changed (5)

- Updated `binance-common` library to version `4.7.0`
- Updated Dependencies

#### WebSocket Streams

- Deleted parameter `id`
  - affected methods:
    - `com_announcement_en()` (`com_announcement_en` stream)
- Signed connections are now handled by `binance-common` (`WebSocketStreamBase(..., signed=True)`)
- Fixed the module description, which was copied from the W3W Prediction connector

## 1.0.0 - 2026-10-15

- Initial release
