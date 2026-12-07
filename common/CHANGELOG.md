# Changelog

## 4.11.1 - 2026-12-07

### Changed (1)

- User data stream events now keep their event type `e`, available in `additional_properties` and in `to_dict()`.

## 4.11.0 - 2026-12-04

### Added (2)

- Added Sphinx documentation and a Read the Docs configuration.
- Added a header to every source and test file.

### Changed (3)

- Fixed WebSocket Streams subscriptions failing when `stream_url` is an empty string.
- `<pair>` and `<underlying>` values in stream names are now lowercased like `<symbol>`.
- REST error responses with an empty or malformed JSON body now raise the error for their HTTP status instead of `NetworkError`.

## 4.10.0 - 2026-11-17

### Changed (5)

- Fixed a WebSocket connection staying listed, open and silent after a message that is not a JSON object: such messages are now logged and reported as an `error` event, and the connection keeps reading. (#588)
- A failed PONG reply to a server PING is now retried twice, 0.5 s apart; if it still fails, the connection emits `error` and `close` and is removed from the pool instead of staying open and silent. Any other unexpected error in the receive loop is handled the same way. (#588)
- Fixed `close_connection(connection=c)` not stopping a replacement already in progress (`serverShutdown` or the 23 h rotation): the replacement is now abandoned, its new connection is closed, and a single `close` event is emitted. (#589)
- `close_connection(connection=c, close_session=True)` now closes the shared `aiohttp` session only once no other connection uses it, so closing one connection no longer breaks the others. Closing all connections, or the last one, still closes the session. (#589)
- Proxy usernames and passwords are now percent-encoded, so characters such as `#`, `/`, `?`, `@` or `%` no longer break the proxy URL or change the credentials sent. If you encoded them yourself as a workaround, pass the plain values instead. (#583)

## 4.9.0 - 2026-11-06

### Added (1)

- Added `ConnectionClosedError`, raised for a WebSocket request whose connection closed before it was answered.

### Changed (8)

- Fixed WebSocket requests in flight during a `serverShutdown` or the 23 h rotation timing out although the server answered them. The new connection is now opened, logged on and subscribed first; the old one is closed only after its requests are answered. 
- Fixed new WebSocket requests being sent on a connection that was shutting down or being replaced. 
- WebSocket requests whose connection closes now return `{"error": "connection_closed"}` at once instead of `{"error": "timeout"}` after 20 s. Like a timeout, the request may still have been executed: check an order with `order.status` or its `newClientOrderId` before sending it again. 
- WebSocket API requests now wait for `ConfigurationWebSocketAPI.timeout` (default 5000 ms) instead of a fixed 20 s. WebSocket Streams requests still wait 20 s. 
- The session of a replaced WebSocket API connection is now logged out before the connection is closed.
- When a connection cannot be replaced, the old one is kept in use and the replacement is tried again after 60 s.
- Fixed REST requests opening a new connection every time when `https_agent` was set: the adapter is now mounted once per session, so keep-alive connections are reused.
- WebSocket API connections now pass `aiohttp.ClientWSTimeout` to `ws_connect`, fixing the `aiohttp` deprecation warning for a `float` timeout.

## 4.8.0 - 2026-10-29

### Changed (2)

- Updated Dependencies
- Added python version `3.15`

### Removed (1)

- Dropped support for Python `3.10` (minimum supported version is now `3.11`)

## 4.7.1 - 2026-10-29

### Changed (1)

- Updated Dependencies

## 4.7.0 - 2026-10-23

### Added (1)

- Added `ws_streams_placeholder_preserve_case`, which keeps the case of stream names.

### Changed (5)

- Fixed WebSocket Streams not subscribing again to a stream after its connection dropped. (#576)
- Fixed user data subscriptions being lost after a WebSocket API reconnect: they are now sent again on the new connection, signed again for `userDataStream.subscribe.signature`, and follow the new `subscriptionId`. Subscriptions closed with `userDataStream.unsubscribe` or `session.logout` are no longer subscribed again. Also fixed user data events dropped in pool mode and the receive loop stopping on a reply that arrived after its timeout. (#578)
- `DELETE` requests that time out while waiting for the response are no longer retried, as the first one may already have been applied. (#578)
- Fixed enum values in WebSocket Streams names (#577), and `Decimal` parameters are now sent in fixed-point notation, e.g. `0.00000001` instead of `1E-8`. (#579)
- Updated `pyproject.toml` dependencies

## 4.6.0 - 2026-10-15

### Added (2)

- Added signed WebSocket Streams support: `WebSocketStreamBase(..., signed=True)` signs the connection URL on every connect and reconnect, sends the API key, and subscribes with `command`/`value` messages. `ConfigurationWebSocketStreams` now accepts `api_key`, `api_secret`, `private_key` and `private_key_passphrase`.
- Added the `CMS_WS_STREAMS_PROD_URL` and `W3W_PREDICTION_WS_STREAMS_PROD_URL` base URLs.

### Changed (5)

- Fixed the session re-logon after a WebSocket API reconnect being sent unsigned and marked as successful without a server response. It is now signed, waits for the server, and is retried on later reconnects. (#569)
- Fixed `session.logout` leaving the connection marked as logged on, so later signed requests were sent unsigned.
- Fixed clients in the same process sharing their stream subscriptions, so a client following a stream name already used by another client (e.g. Spot and USDⓈ-M Futures) received the other client's data. (#570)
- Fixed WebSocket API requests rejected as malformed when a parameter was an `int`: `int` and `Decimal` parameters are now sent as strings.
- Updated `pyproject.toml` dependencies

### Removed (1)

- Removed the module-level `global_stream_connections` and `global_user_stream_connections` from `binance_common.websocket`: each client now keeps its own `stream_connections` and `user_stream_connections`.

## 4.5.1 - 2026-10-06

### Changed (3)

- Fixed HTTP `500`, `502`, `503` and `504` responses never being retried: `GET` and `DELETE` requests are now retried up to `retries` times before raising `ServerError`.
- Fixed network errors being retried one time less than `retries`: a request is now sent up to `retries + 1` times in total.
- Signed requests are now signed again on each retry, so a retried request gets a fresh `timestamp` and `signature` instead of reusing ones that may fall outside `recvWindow`. A `timestamp` set on the request parameters is still kept.

## 4.5.0 - 2026-09-23

### Added (1)

- Added credential redaction to `repr()`, `str()`, `vars()` and `__dict__` of `ConfigurationRestAPI`, `ConfigurationWebSocketAPI` and `ConfigurationWebSocketStreams`, so logging a configuration no longer exposes API keys, secrets or private keys. Reading an attribute is unchanged: `configuration.api_key` still returns the real key.

### Changed (3)

- A `timestamp` already set on the request parameters is now kept instead of being overwritten, on both the REST API and the WebSocket API.
- WebSocket connections now resolve `https_agent` before connecting: leaving it unset uses the default verified TLS context, and `https_agent=False` warns that certificate verification is disabled.
- Fixed a response being returned as a raw payload when the endpoint sends a number where the model declares a `StrictStr`, or a string where it declares a `StrictInt`: `relax_model_strictness()` relaxes those two scalars so the response is parsed into the model.

### Removed (1)

- Removed the `Web3 Wallet` base url and the `web3_headers` parameter of `send_request()`.

## 4.4.0 - 2026-09-02

### Added (1)

- Added `retry_after` to `TooManyRequestsError` and `RateLimitBanError`.

### Changed (3)

- Fixed user data stream events not being matched to their schema when the event name is `SCREAMING_SNAKE_CASE`, such as `ORDER_TRADE_UPDATE`.
- Fixed user data events received on a combined stream being passed to the callback as a raw payload.
- Fixed `klines` and `uiKlines` failing on the WebSocket API with `type object 'int' has no attribute 'is_array'`.

## 4.3.0 - 2026-08-18

### Added (1)

- Added `Stocks` base url

## 4.2.0 - 2026-08-07

### Added (1)

- Added a `reconnect` connection event to `on_connection()` and `off_connection()`, fired when a connection is being replaced by a planned reconnect.

### Changed (2)

- `close` is now only emitted when a connection is gone for good: a connection being replaced by a reconnect emits `reconnect` instead, so consumers no longer have to guess against `connection.reconnect` / `reconnect_tasks`.
- Update Dependencies

## 4.1.0 - 2026-07-30

### Added (1)

- Added `reconnect_attempts` to `ConfigurationWebSocketAPI` and `ConfigurationWebSocketStreams` to retry a failed reconnection instead of giving up after the first attempt. Must be between `1` and `10` (default: `3`).

### Changed (9)

- Update Websocket Response type.
- Add Websocket optional `open`, `ping`, `pong`, `close`, `error` event type callbacks through `on_connection()`. 
- Add `off_connection()` to unregister connection event callbacks.
- Handle Websocket ping/pong manually so the `ping` and `pong` callbacks are received on both Websocket Streams and Websocket API connections.
- Send a single `SUBSCRIBE`/`UNSUBSCRIBE` message per connection instead of one message per stream, on `subscribe()`, `unsubscribe()` and when streams are restored after a reconnection.
- Track the scheduled connection rotation per connection and cancel it when that connection is closed, discarded or replaced, so rotations no longer accumulate over time.
- Allow `reconnect()` to be called directly to reconnect immediately, without going through `schedule_reconnect()`.
- Fixed a connection closed by the user being reconnected on `serverShutdown`, as the flag guarding it was read from the wrong object and never set.
- Fixed the connection id being reused as the request id when restoring streams after a reconnection, which sent a UUID where an integer id is required.

## 4.0.3 - 2026-07-13

### Added (1)

- Added `Alpha Websocket Streams` base url

## 4.0.2 - 2026-06-26

### Added (1)

- Added `W3W Prediction` base url

## 4.0.1 - 2026-06-17

### Changed (1)

- Fixed `web3_signature` signature error

## 4.0.0 - 2026-06-09

### Changed (2)

- Updated `send_request()` to accept web3 requests
- Updated `pyproject.toml` dependencies

## 3.10.0 - 2026-05-29

### Removed (1)

- Removed `DERIVATIVES_TRADING_PORTFOLIO_MARGIN_REST_API_TESTNET_URL` and `DERIVATIVES_TRADING_PORTFOLIO_MARGIN_WS_STREAMS_TESTNET_URL` constant as the testnet environment is not available for `portfolio margin`.

## 3.9.2 - 2026-05-22

### Changed (1)

- Updated `pyproject.toml` dependencies

## 3.9.1 - 2026-04-29

### Changed (1)

- Updated `pyproject.toml` dependencies

## 3.9.0 - 2026-04-29

### Updated (1)

- Fix `WebSocketCommon` reconnection logic to properly handle reconnections and avoid multiple concurrent reconnection attempts.

## 3.8.0 - 2026-03-26

### Added (2)

- Added `py.typed` file to indicate that the package supports type hints.
- Added clear cache option to `Signer` class to allow clearing cached signatures.

### Updated (4)

- Fix bug with exposing secrets on messages logging.
- Updated `print` statement to be logged instead of printed.
- Updated mutable default parameter to avoid shared state between instances.
- Updated `tox.ini` file

## 3.7.0 - 2026-03-16

### Added (1)

- Added `serverShutdown` event handler.

## 3.6.0 - 2026-02-11

### Updated (2)

- Updated `ws_api_payload` function to include the `id` sent in the payload.
- Updated `pyproject.toml` dependencies

## 3.5.0 - 2026-01-29

### Updated (1)

- Fixed `WebsocketStream` method `Subscribe` when sending multiple streams in a single request.

## 3.4.1 - 2026-01-23

### Added (1)

- Added `Alpha` base url

## 3.4.0 - 2026-01-13

### Changed (1)

- Support Derivatives Trading Options different WS Streams URL paths.

## 3.3.0 - 2025-12-22

### Changed (6)

- Added `body` parameter to `send_request` function for Rest API http requests.
- Added `return_rate_limits` parameter to `ConfigurationWebSocketAPI` to avoid receiving rate limit headers.
- Added `id_strict_int` parameter to `WebSocketStreamBase` to fix `Derivatives Trading Options` error.
- Updated returned error value in `send_request` function.
- Updated Websocket `timeout` and `reconnect_delay` to be in milliseconds.
- Updated `backoff` to be in milliseconds.

## 3.2.0 - 2025-10-10

### Changed (1)

- Fixed issue with response model deserialization in `send_request` function in `utils.py`.

## 3.1.1 - 2025-09-16

### Changed (1)

- Fixed missing enum check in `clean_none_value`.

## 3.1.0 - 2025-09-12

### Changed (3)

- Updated WebsocketStream user data stream response handler
- Updated Encoded request matrix handler
- Fix decimal type in request parameters

## 3.0.0 - 2025-09-05

### Added (2)

- Support automatic session re-logon on reconncetions/renewals when session is already logged on (`Session re-logon` option on `WebSocketAPIBase`).
- Added the `api_key` parameter to include `apiKey` in WebsocketAPI request parameters.

### Changed (2)

- Fixed return type mismatch by returning the raw value.
- Updated `WebsocketAPI` user data return value to match its type.

## 2.0.0 - 2025-08-22

### Changed (3)

- Added custom REST headers
- Added `subscribe_user_data`, `on` and `unsubscribe` method to `WebSocketAPIBase`
- Updated `RequestStream` response type to `RequestStreamHandle`

## 1.2.0 - 2025-08-07

### Changed (1)

- Fixed empty array response handling in `utils.py`.

## 1.1.0 - 2025-08-06

### Changed (2)

- Updated `list_subscribe` method `json_msg` format and response.
- Added Enum serialization in `utils.py` to handle Enum values.

## 1.0.0 - 2025-01-16

First release
