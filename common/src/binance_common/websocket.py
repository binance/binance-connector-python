# Binance Connector Python - binance-common
# Common types and utilities shared by the Binance modular connectors.
#
# Repository:    https://github.com/binance/binance-connector-python
# Documentation: https://developers.binance.com
# Issues:        https://github.com/binance/binance-connector-python/issues
#
# Copyright (c) 2025 Binance
# SPDX-License-Identifier: MIT
# Provided "as is", without warranty of any kind. See LICENCE for full terms.
# Use of the Binance API is subject to https://www.binance.com/en/terms

import aiohttp
import asyncio
import copy
import inspect
import json
import logging
import secrets

from pydantic import BaseModel
from typing import Callable, Optional, Dict, Generic, Union, TypeVar, Type
from collections import defaultdict
from urllib.parse import quote, urlencode

from binance_common.configuration import (
    ConfigurationWebSocketAPI,
    ConfigurationWebSocketStreams,
)
from binance_common.constants import (
    AUTO_RECONNECT_INTERVAL_SECONDS,
    DEFAULT_RECONNECT_ATTEMPTS,
    DEFAULT_WS_REQUEST_TIMEOUT_SECONDS,
    MAX_RECONNECT_ATTEMPTS,
    PONG_RETRY_ATTEMPTS,
    PONG_RETRY_DELAY_SECONDS,
    REPLACEMENT_RETRY_DELAY_SECONDS,
    SUBSCRIBE_MESSAGE_DELAY_SECONDS,
    SUPPORTED_CONNECTION_EVENTS,
    WebsocketMode,
)
from binance_common.errors import ConnectionClosedError
from binance_common.models import (
    WebsocketApiResponse,
    WebsocketApiOptions,
    WebsocketApiUserDataEndpoints,
)
from binance_common.signature import Signers
from binance_common.utils import (
    get_signature,
    get_timestamp,
    get_uuid,
    get_random_int,
    parse_proxies,
    parse_user_event,
    parse_ws_rate_limit_headers,
    redact_sensitive_info,
    resolve_https_agent,
    ws_api_payload,
)

T = TypeVar("T", bound=BaseModel)


class StreamConnectionsMap:
    def __init__(self):
        self.stream_connections_map: dict[Union[str, int], WebSocketConnection] = {}


class WebSocketConnection:
    """Represents a WebSocket connection.

    Attributes:
        id (Union[str, int]): Unique identifier for the WebSocket connection.
        pending_request (dict): Dictionary to hold pending requests.
        stream_callback_map (dict): Map of stream names to their callback functions.
        connection_callback_map (defaultdict[list]): Map of connection-level event names
            to lists of registered callback functions.
        response_types (dict): Map of stream names to their response types.
        ws_type (str): Type of WebSocket connection (API or Stream).
        websocket (aiohttp.ClientWebSocketResponse): The WebSocket response object.
        reconnect (bool): Flag indicating if the connection should reconnect.
        is_open (bool): Flag indicating if the connection is currently open.
        is_being_replaced (bool): Flag indicating that this connection is being
            replaced by a reconnect, so it must not be discarded or treated as
            closed by the user while its replacement is established.
        close_emitted (bool): Flag indicating that the `close` event has already
            been emitted for this connection, so it is never reported twice.
        reconnect_emitted (bool): Flag indicating that the `reconnect` event has
            already been emitted for this connection, so a planned replacement
            is never reported twice.
        is_session_log_on (bool): Flag indicating if the session is logged on.
        session_logon_request (Optional[dict]): The session logon request data.
        user_data_requests (dict): Map of user data subscription IDs to the
            request that opened them, kept so a reconnect can subscribe again.
        url_path (Optional[str]): The URL path for the WebSocket connection.
        close_initiated (bool): Flag indicating that the user asked for this
            connection to be closed, so it must not be reconnected.
        closing_after_replacement (bool): Flag indicating that the library is
            closing this connection because a replacement has taken over, as
            opposed to the user closing it.
        scheduled_reconnect_task (Optional[asyncio.Task]): The pending automatic
            reconnect task, kept so it can be cancelled when the connection is
            replaced or closed.
        accepts_requests (bool): Flag indicating that new requests and
            subscriptions may be sent on this connection. It is cleared while a
            replacement is being prepared, while an old connection drains after
            being replaced, and once the connection has closed.
    """

    def __init__(
        self,
        websocket: aiohttp.ClientWebSocketResponse,
        id: Union[str, int],
        ws_type: str,
        url_path: Optional[str] = None,
    ):
        self.id = id
        self.pending_request = {}
        self.stream_callback_map = {}
        self.connection_callback_map = defaultdict(list)
        self.response_types = {}
        self.ws_type = ws_type
        self.websocket = websocket
        self.reconnect = False
        self.is_open = True
        self.is_being_replaced = False
        self.close_emitted = False
        self.reconnect_emitted = False
        self.is_session_log_on = False
        self.session_logon_request = None
        self.user_data_requests = {}
        self.url_path = url_path
        self.close_initiated = False
        self.closing_after_replacement = False
        self.scheduled_reconnect_task = None
        self.accepts_requests = True

    def cancel_scheduled_reconnect(self) -> None:
        """Cancel the pending automatic reconnect for this connection."""

        if self.scheduled_reconnect_task is None:
            return

        task = self.scheduled_reconnect_task
        self.scheduled_reconnect_task = None
        if task is not asyncio.current_task():
            task.cancel()


class WebSocketCommon:
    def __init__(
        self,
        configuration: Union[ConfigurationWebSocketAPI, ConfigurationWebSocketStreams],
        user_data_endpoints: Optional[WebsocketApiUserDataEndpoints] = None,
    ):
        """Initialize the WebSocketCommon class.

        Args:
            configuration (Union[ConfigurationWebSocketAPI, ConfigurationWebSocketStreams]): Configuration object.
        """

        self.connections = []
        self.reconnect_tasks = []
        self.background_tasks = set()
        self.round_robin_index = 0
        self.configuration = configuration
        self.session = None
        self.user_data_endpoints = user_data_endpoints
        self.stream_connections = StreamConnectionsMap()
        self.user_stream_connections = StreamConnectionsMap()
        self.user_stream_handles = {}
        self.user_data_subscribe_connections = {}
        self.signed = False

    def _forget_connection_streams(self, connection: WebSocketConnection) -> None:
        """Drop every stream mapping that points at a connection.

        A connection that is gone for good must not be left in the stream
        maps, or a later subscribe would treat its streams as still live and
        silently skip them.

        Args:
            connection (WebSocketConnection): The connection being forgotten.
        """

        for stream_map in (self.stream_connections, self.user_stream_connections):
            for stream in [
                stream
                for stream, mapped in stream_map.stream_connections_map.items()
                if mapped is connection
            ]:
                stream_map.stream_connections_map.pop(stream, None)
                if stream_map is self.user_stream_connections:
                    self.user_stream_handles.pop(stream, None)

        for subscription_id in [
            subscription_id
            for subscription_id, mapped in self.user_data_subscribe_connections.items()
            if mapped is connection
        ]:
            self.user_data_subscribe_connections.pop(subscription_id, None)

    def _request_timeout(self) -> float:
        """Return how long to wait for the reply to a request, in seconds.

        Returns:
            float: The timeout in seconds.
        """

        timeout = getattr(self.configuration, "timeout", None)
        if (
            isinstance(timeout, (int, float))
            and not isinstance(timeout, bool)
            and timeout > 0
        ):
            return timeout / 1000
        return DEFAULT_WS_REQUEST_TIMEOUT_SECONDS

    def _request_connections(
        self, url_path: Optional[str] = None
    ) -> list[WebSocketConnection]:
        """Return the connections that new requests may be sent on.

        Args:
            url_path (Optional[str]): Only consider connections serving this
                URL path. ``None`` or an empty string means any connection.

        Returns:
            list[WebSocketConnection]: The usable connections, in pool order.
        """

        return [
            connection
            for connection in self.connections
            if not connection.reconnect
            and connection.accepts_requests
            and (not url_path or connection.url_path == url_path)
        ]

    def _pick_request_connection(self) -> Optional[WebSocketConnection]:
        """Pick the connection for a new request.

        Returns:
            Optional[WebSocketConnection]: The first usable connection in
                single mode, the next one in round-robin order in pool mode,
                or None when no connection is usable.
        """

        candidates = self._request_connections()
        if not candidates:
            return None

        if self.configuration.mode == WebsocketMode.SINGLE:
            return candidates[0]

        connection = candidates[self.round_robin_index % len(candidates)]
        self.round_robin_index = (self.round_robin_index + 1) % len(candidates)
        return connection

    @staticmethod
    def _fail_pending_requests(connection: WebSocketConnection, reason: str) -> None:
        """Fail every request on a connection that is still waiting for a reply.

        Args:
            connection (WebSocketConnection): The connection that has ended.
            reason (str): Why the requests failed.
        """

        pending = list(connection.pending_request.values())
        connection.pending_request.clear()

        for future in pending:
            if future.done():
                continue
            future.set_exception(ConnectionClosedError(reason))
            future.exception()

    async def _drain_and_close(
        self,
        connection: WebSocketConnection,
        timeout: Optional[float] = None,
    ) -> None:
        """Close a replaced connection once its in-flight requests are answered.

        Args:
            connection (WebSocketConnection): The replaced connection.
            timeout (Optional[float]): The longest time to wait, in seconds.
                Defaults to the request timeout.
        """

        if timeout is None:
            timeout = self._request_timeout()

        loop = asyncio.get_running_loop()
        deadline = loop.time() + timeout

        while (
            any(not future.done() for future in connection.pending_request.values())
            and not connection.websocket.closed
            and loop.time() < deadline
        ):
            await asyncio.sleep(0.05)

        unanswered = sum(
            1 for future in connection.pending_request.values() if not future.done()
        )
        if unanswered:
            logging.warning(
                f"Closing replaced WebSocket {connection.id} with {unanswered} "
                f"request(s) still unanswered."
            )

        if connection.is_session_log_on is True:
            await self._log_out_session(connection)

        connection.closing_after_replacement = True
        await self.close_connection(connection, False)

    async def _log_out_session(self, connection: WebSocketConnection) -> bool:
        """Log out the session on a connection that is about to be closed.

        Args:
            connection (WebSocketConnection): The connection to log out.

        Returns:
            bool: Whether the server confirmed the logout.
        """

        endpoint = getattr(self.user_data_endpoints, "user_data_stream_logout", None)
        if not endpoint or connection.websocket.closed:
            # Nothing to send it with; the session ends with the socket.
            connection.is_session_log_on = False
            return False

        payload = {"method": endpoint, "params": {}, "id": get_uuid()}
        confirmed = False
        try:
            future = await WebSocketCommon.send_message(self, payload, connection)
            response = await asyncio.wait_for(future, timeout=self._request_timeout())
            confirmed = response.get("status") == 200
            if not confirmed:
                raise ValueError(response.get("error") or response)
            logging.info(f"Session logged out on replaced WebSocket {connection.id}.")
        except Exception as e:
            if isinstance(e, asyncio.TimeoutError):
                e = TimeoutError(f"no response to {endpoint}")
            connection.pending_request.pop(payload["id"], None)
            logging.warning(
                f"Session logout failed on replaced WebSocket {connection.id}, "
                f"closing it anyway: {e}"
            )
        finally:
            connection.is_session_log_on = False

        return confirmed

    async def connect(
        self,
        url: str,
        configuration: Union[ConfigurationWebSocketAPI, ConfigurationWebSocketStreams],
        ws_id: Optional[Union[str, int]] = None,
        url_paths: Optional[list[str]] = None,
    ):
        """Connect to the Binance WebSocket server.

        Args:
            url (str): WebSocket URL.
            configuration (Union[ConfigurationWebSocketAPI, ConfigurationWebSocketStreams]): Configuration object.
            ws_id (Optional[Union[str, int]]): Optional WebSocket ID for the connection.
            url_paths (Optional[list[str]]): Optional list of URL paths for the connection.
        """

        try:
            if self.session is None:
                self.session = aiohttp.ClientSession()

            pool_size = (
                configuration.pool_size
                if configuration.mode == WebsocketMode.POOL
                else 1
            )
            urls = url_paths if url_paths else [None]

            for url_path in urls:
                for _ in range(pool_size):
                    await self.init_connection(
                        url, configuration, ws_id=ws_id, url_path=url_path
                    )
            return self
        except Exception as e:
            logging.error(f"WebSocket failed to connect: {e}")

    async def init_connection(
        self,
        url,
        configuration: Union[ConfigurationWebSocketAPI, ConfigurationWebSocketStreams],
        url_path: Optional[str] = None,
        ws_id: Optional[Union[str, int]] = None,
    ):
        """Initialize a WebSocket connection.

        Args:
            url (str): WebSocket URL.
            configuration (Union[ConfigurationWebSocketAPI, ConfigurationWebSocketStreams]): Configuration object.
            url_path (Optional[str]): Optional URL path for the connection.
            ws_id (Optional[Union[str, int]]): Optional WebSocket ID for the connection.
        """

        user_agent = configuration.user_agent

        proxy = (
            parse_proxies(self.configuration.proxy)[configuration.proxy["protocol"]]
            if configuration.proxy is not None
            else None
        )
        ssl_option = resolve_https_agent(configuration.https_agent)

        if configuration.time_unit:
            url = f"{url}?timeUnit={configuration.time_unit.value}"
        logging.info(f"Connecting to {url} with proxy {proxy}")

        if url_path:
            url = url.replace("/stream", f"/{url_path}/stream")

        if type(configuration).__name__ == "ConfigurationWebSocketAPI":
            websocket = await self.session.ws_connect(
                url,
                compress=configuration.compression,
                headers={"User-Agent": user_agent},
                max_msg_size=20 * 1024 * 1024,
                proxy=proxy,
                ssl=ssl_option,
                timeout=aiohttp.ClientWSTimeout(ws_close=configuration.timeout / 1000),
                autoping=False,
            )
            if ws_id:
                id = ws_id
            else:
                id = (
                    websocket._response.headers.get("x-mbx-uuid")
                    if websocket._response.headers.get("x-mbx-uuid")
                    else get_uuid()
                )
        else:
            headers = {"User-Agent": user_agent}
            if self.signed:
                headers["X-MBX-APIKEY"] = configuration.api_key or ""

            websocket = await self.session.ws_connect(
                url,
                compress=configuration.compression,
                headers=headers,
                max_msg_size=20 * 1024 * 1024,
                proxy=proxy,
                ssl=ssl_option,
                autoping=False,
            )
            id = ws_id if ws_id else get_uuid()

        logging.info(f"Establishing Websocket connection with id {id} to: {url}")
        connection = WebSocketConnection(
            websocket, id, type(configuration).__name__, url_path
        )

        self.connections.append(connection)

        connection.scheduled_reconnect_task = asyncio.create_task(
            self.schedule_reconnect(
                connection, configuration, AUTO_RECONNECT_INTERVAL_SECONDS
            )
        )
        asyncio.create_task(self.receive_loop(connection))

    async def receive_loop(self, connection: WebSocketConnection):
        """Continuously receive messages from the WebSocket server.

        Args:
            connection (WebSocketConnection): WebSocket connection object.
        """

        try:
            await self._receive_messages(connection)
        except asyncio.CancelledError:
            raise
        except Exception as e:
            logging.error(
                f"Receive loop for WebSocket {connection.id} stopped "
                f"unexpectedly: {e}"
            )
            self._emit_connection_event(connection, "error", e)
            self._emit_close_event(connection)
            await self._discard_connection(connection)
        finally:
            connection.accepts_requests = False
            self._fail_pending_requests(
                connection,
                f"WebSocket {connection.id} closed before a response was "
                f"received; the request may still have been executed.",
            )

    async def _receive_messages(self, connection: WebSocketConnection):
        """Read and dispatch messages until the WebSocket closes.

        Args:
            connection (WebSocketConnection): WebSocket connection object.
        """

        loop_reported_close = False
        async for msg in connection.websocket:
            if msg.type == aiohttp.WSMsgType.TEXT:
                try:
                    data = json.loads(msg.data)
                except ValueError as e:
                    logging.error(
                        f"Ignoring a non-JSON message on WebSocket "
                        f"{connection.id}: {e}"
                    )
                    self._emit_connection_event(connection, "error", e)
                    continue
                if self.signed:
                    data = self.parse_signed_stream_message(data)
                if not isinstance(data, dict):
                    error = ValueError(
                        f"Expected a JSON object, received {type(data).__name__}"
                    )
                    logging.error(
                        f"Ignoring a message on WebSocket {connection.id}: {error}"
                    )
                    self._emit_connection_event(connection, "error", error)
                    continue

                request_id = data.get("id")
                if request_id and request_id in connection.pending_request:
                    future = connection.pending_request.pop(request_id)
                    if future.done():
                        logging.warning(
                            f"Ignoring a late response for request {request_id}: "
                            f"its caller stopped waiting."
                        )
                    elif data.get("error"):
                        logging.error(
                            f"Error received from server for request "
                            f"{request_id}: {data['error']}"
                        )
                        future.set_exception(ValueError(data["error"]))
                    else:
                        future.set_result(data)
                elif (
                    isinstance(data.get("event"), dict)
                    and data["event"].get("e") == "serverShutdown"
                    and not connection.reconnect
                    and connection.id not in self.reconnect_tasks
                    and not connection.close_initiated
                    and not connection.is_being_replaced
                ):
                    logging.warning(
                        "Server shutdown event received, opening a replacement "
                        "connection"
                    )
                    connection.cancel_scheduled_reconnect()
                    connection.is_being_replaced = True
                    task = asyncio.create_task(
                        self.schedule_reconnect(connection, self.configuration, 0)
                    )
                    self.background_tasks.add(task)
                    task.add_done_callback(self.background_tasks.discard)
                else:
                    if data.get("error"):
                        logging.error(f"Error received from server: {data['error']}")
                        self._emit_connection_event(connection, "error", data["error"])
                        continue

                    stream = data.get("stream")
                    subscription_id = data.get("subscriptionId")

                    key = stream or subscription_id
                    callbacks = (
                        connection.stream_callback_map.get(key)
                        if key is not None
                        else None
                    )

                    if callbacks:
                        try:
                            if stream:
                                response_model = connection.response_types.get(stream)
                                payload = data["data"] if response_model else data

                                for callback in callbacks:
                                    if response_model:
                                        if response_model.__pydantic_fields__.get(
                                            "one_of_schemas"
                                        ):
                                            parsed = (
                                                [
                                                    parse_user_event(
                                                        item, response_model
                                                    )
                                                    for item in payload
                                                ]
                                                if isinstance(payload, list)
                                                else parse_user_event(
                                                    payload, response_model
                                                )
                                            )
                                        elif isinstance(payload, list):
                                            parsed = [
                                                response_model.model_validate_json(
                                                    json.dumps(item)
                                                )
                                                for item in payload
                                            ]
                                        else:
                                            parsed = response_model.model_validate_json(
                                                json.dumps(payload)
                                            )
                                        callback(parsed)
                                    else:
                                        callback(payload)
                            else:
                                response_model = connection.response_types.get(
                                    subscription_id
                                )
                                payload = data["event"]

                                for callback in callbacks:
                                    if response_model:
                                        if isinstance(payload, list):
                                            parsed = [
                                                parse_user_event(item, response_model)
                                                for item in payload
                                            ]
                                        else:
                                            parsed = parse_user_event(
                                                payload, response_model
                                            )
                                        callback(parsed)
                                    else:
                                        callback(payload)
                        except Exception as e:
                            logging.error(f"Error in callback for key {key}: {e}")
                            self._emit_connection_event(connection, "error", e)
                    else:
                        logging.info(f"Received message: {data}")
            elif msg.type == aiohttp.WSMsgType.PING:
                logging.info(f"Received PING from server for {connection.id}")
                pong_error = await self._send_pong(connection, msg.data)
                if pong_error is not None:
                    self._emit_connection_event(connection, "error", pong_error)
                    self._emit_close_event(connection)
                    await self._discard_connection(connection)
                    loop_reported_close = True
                    break
                self._emit_connection_event(connection, "ping", msg.data)

            elif msg.type == aiohttp.WSMsgType.PONG:
                logging.info(f"Received PONG from server for {connection.id}")
                self._emit_connection_event(connection, "pong", msg.data)

            elif msg.type == aiohttp.WSMsgType.ERROR:
                err = connection.websocket.exception()
                logging.error(
                    f"Received error from server on WebSocket {connection.id}: {err}"
                )
                self._emit_connection_event(connection, "error", err)
                self._emit_close_event(connection)
                await self._discard_connection(connection)
                loop_reported_close = True
                break

            elif msg.type == aiohttp.WSMsgType.CLOSE:
                logging.info("WebSocket closed")
                self._emit_close_event(connection)
                await self._discard_connection(connection)
                loop_reported_close = True
                break

        if not loop_reported_close:
            logging.info("WebSocket connection closed")
            self._emit_close_event(connection)
            await self._discard_connection(connection)

    async def _send_pong(
        self, connection: WebSocketConnection, data: bytes
    ) -> Optional[Exception]:
        """Answer a server PING, retrying a failed send a few times.

        Args:
            connection (WebSocketConnection): The connection that was pinged.
            data (bytes): The PING payload to echo back.

        Returns:
            Optional[Exception]: None once the PONG is sent, otherwise the last
                error. A closed socket is not retried.
        """

        attempts = 1 + PONG_RETRY_ATTEMPTS
        for attempt in range(1, attempts + 1):
            try:
                await connection.websocket.pong(data)
                return None
            except Exception as e:
                if connection.websocket.closed or attempt == attempts:
                    logging.error(
                        f"Could not answer PING on WebSocket {connection.id} "
                        f"after {attempt} attempt(s): {e}"
                    )
                    return e
                logging.warning(
                    f"PONG attempt {attempt}/{attempts} failed on WebSocket "
                    f"{connection.id}: {e}; retrying in "
                    f"{PONG_RETRY_DELAY_SECONDS}s."
                )
                await asyncio.sleep(PONG_RETRY_DELAY_SECONDS)

    def _emit_close_event(self, connection: WebSocketConnection) -> None:
        """Mark a connection closed and emit its `close` event.

        Args:
            connection (WebSocketConnection): The connection that has closed.
        """

        connection.is_open = False

        if connection.is_being_replaced:
            logging.debug(
                f"WebSocket {connection.id} is being replaced by a reconnect; "
                f"not emitting 'close'."
            )
            return

        if connection.close_emitted:
            logging.debug(
                f"WebSocket {connection.id} already reported as closed; "
                f"not emitting 'close' again."
            )
            return

        connection.close_emitted = True
        self._emit_connection_event(connection, "close")

    def _emit_reconnect_event(self, connection: WebSocketConnection) -> None:
        """Mark a connection as replaced and emit its `reconnect` event.

        Args:
            connection (WebSocketConnection): The connection being replaced.
        """

        connection.is_open = False

        if connection.reconnect_emitted:
            logging.debug(
                f"WebSocket {connection.id} already reported as reconnecting; "
                f"not emitting 'reconnect' again."
            )
            return

        connection.reconnect_emitted = True
        self._emit_connection_event(connection, "reconnect")

    async def _discard_connection(self, connection: WebSocketConnection) -> None:
        """Close a dead socket and stop handing it out for new messages.

        Args:
            connection (WebSocketConnection): The connection that has ended.
        """

        if connection.reconnect or connection.is_being_replaced:
            return

        connection.cancel_scheduled_reconnect()

        if not connection.websocket.closed:
            try:
                await connection.websocket.close()
                logging.info(f"WebSocket {connection.id} closed after failure.")
            except Exception as e:
                logging.error(f"Error closing failed WebSocket {connection.id}: {e}")

        if connection in self.connections:
            self.connections.remove(connection)
            logging.info(f"WebSocket {connection.id} removed from the connection pool.")

        self._forget_connection_streams(connection)

    async def send_message(
        self,
        payload: Dict,
        connection: WebSocketConnection,
    ):
        """Send a message to the WebSocket server.

        Args:
            payload (Dict): Payload to send.
            connection (WebSocketConnection): WebSocket connection object.
        """

        websocket = connection.websocket
        if payload.get("id") not in connection.pending_request:
            future = asyncio.get_event_loop().create_future()
            connection.pending_request[payload.get("id")] = future
        else:
            future = connection.pending_request[payload.get("id")]

        logging.info(
            f"Sending message to WebSocket {connection.id}: {redact_sensitive_info(payload)}"
        )
        await websocket.send_str(json.dumps(payload))
        return future

    async def ping(self, connection: WebSocketConnection):
        """Send a ping message to the WebSocket server.

        Args:
            connection (WebSocketConnection): WebSocket connection object.
        """

        websocket = connection.websocket
        try:
            await websocket.ping()
            logging.info(f"Ping sent to WebSocket {connection.id}")
        except Exception as e:
            logging.error(f"Error sending ping to WebSocket {connection.id}: {e}")

    def _resolve_connections(
        self,
        connection: Optional[Union[WebSocketConnection, str, int]] = None,
    ) -> list[WebSocketConnection]:
        """Resolve a connection selector to the connections it designates.

        Args:
            connection (Optional[Union[WebSocketConnection, str, int]]): A
                connection object, a connection id, or `None` to select every
                connection currently in the pool.

        Returns:
            list[WebSocketConnection]: The matching connections, empty when the
                selector matches nothing.
        """

        if connection is None:
            return list(self.connections)

        if isinstance(connection, WebSocketConnection):
            return [connection]

        return [c for c in self.connections if str(c.id) == str(connection)]

    def on_connection(
        self,
        event: str,
        callback: Callable[..., None],
        connection: Optional[Union[WebSocketConnection, str, int]] = None,
    ) -> None:
        """Register a callback for a connection-level event.

        Args:
            event (str): The connection event to listen for. Supported values are
                `open`, `ping`, `pong`, `reconnect`, `close`, and `error`.
            callback (Callable[..., None]): Callback invoked when the event fires.
                `ping` and `pong` pass the frame payload, `error` passes the
                error, and `open`, `reconnect` and `close` pass nothing. The
                callback may also be declared without parameters to ignore the
                payload.
            connection (Optional[Union[WebSocketConnection, str, int]]): The
                connection to observe, given as a connection object or its id.
                When omitted, every connection of the pool is observed.

        Raises:
            ValueError: If the provided event is not supported.
        """

        self._validate_connection_event(event)

        connections = self._resolve_connections(connection)

        if not connections:
            if connection is None:
                logging.warning(
                    f"No WebSocket connections available to register a "
                    f"'{event}' callback on."
                )
            else:
                logging.warning(f"Connection {connection} not connected.")
            return

        for target in connections:
            registered = target.connection_callback_map[event]

            if callback in registered:
                logging.debug(
                    f"Connection callback for '{event}' is already registered on "
                    f"WebSocket {target.id}; ignoring the duplicate."
                )
                continue

            registered.append(callback)

            if event == "open" and target.is_open:
                self._invoke_connection_callback(target, event, callback)

    def off_connection(
        self,
        event: str,
        callback: Optional[Callable[..., None]] = None,
        connection: Optional[Union[WebSocketConnection, str, int]] = None,
    ) -> None:
        """Unregister connection-level callbacks.

        Args:
            event (str): The connection event to stop listening for.
            callback (Optional[Callable[..., None]]): The callback to remove. When
                omitted, every callback registered for the event is removed.
            connection (Optional[Union[WebSocketConnection, str, int]]): The
                connection to detach from, given as a connection object or its id.
                When omitted, every connection of the pool is targeted.

        Raises:
            ValueError: If the provided event is not supported.
        """

        self._validate_connection_event(event)

        connections = self._resolve_connections(connection)

        if not connections and connection is not None:
            logging.warning(f"Connection {connection} not connected.")
            return

        for target in connections:
            registered = target.connection_callback_map.get(event)
            if not registered:
                continue

            if callback is None:
                registered.clear()
                continue

            while callback in registered:
                registered.remove(callback)

    @staticmethod
    def _validate_connection_event(event: str) -> None:
        """Validate that a connection-level event name is supported.

        Args:
            event (str): The connection event name to validate.

        Raises:
            ValueError: If the provided event is not supported.
        """

        if event not in SUPPORTED_CONNECTION_EVENTS:
            raise ValueError(
                f"Unsupported connection event: {event}. "
                f"Supported connection events are: {SUPPORTED_CONNECTION_EVENTS}"
            )

    def _emit_connection_event(
        self,
        connection: WebSocketConnection,
        event: str,
        *args,
    ) -> None:
        """Invoke callbacks registered for a connection-level event.

        Args:
            connection (WebSocketConnection): The target WebSocket connection.
            event (str): The connection event name to emit, such as `open`,
                `close`, `error`, `ping`, or `pong`.
            *args: Positional arguments passed to each registered callback.
        """

        callbacks = connection.connection_callback_map.get(event, [])
        for callback in list(callbacks):
            self._invoke_connection_callback(connection, event, callback, *args)

    def _invoke_connection_callback(
        self,
        connection: WebSocketConnection,
        event: str,
        callback: Callable[..., None],
        *args,
    ) -> None:
        """Invoke a single connection-level callback, isolating its failures.

        Args:
            connection (WebSocketConnection): The target WebSocket connection.
            event (str): The connection event name being emitted.
            callback (Callable[..., None]): Callback to invoke.
            *args: Positional arguments passed to the callback.
        """

        if args:
            try:
                parameters = inspect.signature(callback).parameters.values()
            except (TypeError, ValueError):
                parameters = None

            if parameters is not None:
                accepted = 0
                for parameter in parameters:
                    if parameter.kind is inspect.Parameter.VAR_POSITIONAL:
                        accepted = len(args)
                        break
                    if parameter.kind in (
                        inspect.Parameter.POSITIONAL_ONLY,
                        inspect.Parameter.POSITIONAL_OR_KEYWORD,
                    ):
                        accepted += 1

                args = args[:accepted]

        try:
            result = callback(*args)
            if asyncio.iscoroutine(result):
                asyncio.ensure_future(result)
        except Exception as e:
            logging.error(
                f"Error in '{event}' connection callback for WebSocket "
                f"{connection.id}: {e}"
            )

    async def schedule_reconnect(
        self,
        connection: WebSocketConnection,
        configuration: Union[ConfigurationWebSocketAPI, ConfigurationWebSocketStreams],
        delay: int,
        close_old_connection: bool = True,
    ):
        """Schedule a reconnect attempt after a delay.

        Args:
            connection (WebSocketConnection): WebSocket connection object.
            configuration (Union[ConfigurationWebSocketAPI, ConfigurationWebSocketStreams]): Configuration object.
            delay (int): Delay in seconds. Use `0` to reconnect immediately;
                :meth:`reconnect` may also be called directly for that.
            close_old_connection (bool): Whether to close the old connection before reconnecting.
        """

        if delay:
            await asyncio.sleep(delay)

        if connection.close_initiated:
            logging.debug(
                f"Skipping reconnect for WebSocket {connection.id}: "
                f"closed by the user."
            )
            return

        if connection not in self.connections:
            logging.debug(
                f"Skipping reconnect for WebSocket {connection.id}: "
                f"no longer in the connection pool."
            )
            return

        if connection.id in self.reconnect_tasks:
            logging.debug(
                f"Skipping reconnect for WebSocket {connection.id}: "
                f"a reconnect is already in flight."
            )
            return

        await self.reconnect(connection, configuration, close_old_connection)

    async def reconnect(
        self,
        connection: WebSocketConnection,
        configuration: Union[ConfigurationWebSocketAPI, ConfigurationWebSocketStreams],
        close_old_connection: bool = True,
    ):
        """Replace a connection with a new one, without dropping requests.

        Args:
            connection (WebSocketConnection): WebSocket connection object.
            configuration (Union[ConfigurationWebSocketAPI, ConfigurationWebSocketStreams]): Configuration object.
            close_old_connection (bool): Whether to close the old connection
                once it has drained. When False, the caller closes it.

        Returns:
            Optional[WebSocketConnection]: The replacement connection, or None
                when every attempt failed.
        """

        connection.cancel_scheduled_reconnect()

        if connection.id not in self.reconnect_tasks:
            self.reconnect_tasks.append(connection.id)

        new_connection = None
        try:
            connection.is_being_replaced = True

            self._emit_reconnect_event(connection)

            max_attempts = min(
                getattr(configuration, "reconnect_attempts", None)
                or DEFAULT_RECONNECT_ATTEMPTS,
                MAX_RECONNECT_ATTEMPTS,
            )
            delay = (configuration.reconnect_delay or 0) / 1000
            attempt = 0
            error = None

            while attempt < max_attempts:
                attempt += 1

                if delay:
                    await asyncio.sleep(delay)

                if connection.close_initiated:
                    logging.info(
                        f"Reconnect for WebSocket {connection.id} abandoned: "
                        f"closed by the user."
                    )
                    connection.reconnect = False
                    connection.is_being_replaced = False
                    self._emit_close_event(connection)
                    return None

                error = None
                try:
                    await self.init_connection(
                        configuration.stream_url,
                        configuration,
                        connection.url_path,
                        connection.id,
                    )
                    new_connection = next(
                        (
                            c
                            for c in self.connections
                            if c.id == connection.id and c is not connection
                        ),
                        None,
                    )
                    if new_connection is not None:
                        new_connection.accepts_requests = False
                        break
                    error = ConnectionError(
                        f"Reconnect failed: no new connection established for "
                        f"WebSocket {connection.id}"
                    )
                except Exception as e:
                    error = e

                logging.error(
                    f"Reconnect attempt {attempt}/{max_attempts} failed for "
                    f"WebSocket {connection.id}: {error}"
                )

            if new_connection is None:
                if connection.id in self.reconnect_tasks:
                    self.reconnect_tasks.remove(connection.id)

                connection.reconnect = False
                connection.is_being_replaced = False
                connection.cancel_scheduled_reconnect()

                self._emit_connection_event(connection, "error", error)

                if connection.accepts_requests and not connection.websocket.closed:
                    connection.is_open = True
                    connection.reconnect_emitted = False
                    logging.warning(
                        f"Could not replace WebSocket {connection.id}; keeping "
                        f"the existing connection and trying again in "
                        f"{REPLACEMENT_RETRY_DELAY_SECONDS}s."
                    )
                    connection.scheduled_reconnect_task = asyncio.create_task(
                        self.schedule_reconnect(
                            connection,
                            configuration,
                            REPLACEMENT_RETRY_DELAY_SECONDS,
                            close_old_connection,
                        )
                    )
                    return None

                self._emit_close_event(connection)

                if connection in self.connections:
                    self.connections.remove(connection)
                    logging.info(
                        f"WebSocket {connection.id} removed from the connection "
                        f"pool after a failed reconnect."
                    )

                self._forget_connection_streams(connection)
                return None

            if connection.close_initiated:
                await self._abandon_replacement(connection, new_connection)
                return None

            if connection.connection_callback_map:
                new_connection.connection_callback_map = defaultdict(
                    list,
                    {
                        event: callbacks.copy()
                        for event, callbacks in connection.connection_callback_map.items()
                    },
                )

            session_logged_on = False
            if connection.session_logon_request and self.configuration.session_re_logon:
                session_logged_on = await self.session_re_log_on(
                    connection.session_logon_request, new_connection
                )

            if connection.close_initiated:
                await self._abandon_replacement(connection, new_connection)
                return None

            connection.accepts_requests = False
            new_connection.accepts_requests = True

            await self._resubscribe_user_streams(
                connection, new_connection, session_logged_on
            )
            await self._resubscribe_global_streams(connection, new_connection)

            if connection.close_initiated:
                await self._abandon_replacement(connection, new_connection)
                return None

            connection.stream_callback_map = {}
            connection.response_types = {}
            self._emit_connection_event(new_connection, "open")
        finally:
            if connection.id in self.reconnect_tasks:
                self.reconnect_tasks.remove(connection.id)

        connection.reconnect = False
        logging.info(f"Reconnected WebSocket {connection.id}")

        if close_old_connection:
            await self._drain_and_close(connection)

        return new_connection

    async def _abandon_replacement(
        self,
        connection: WebSocketConnection,
        new_connection: WebSocketConnection,
    ) -> None:
        """Drop a replacement because the user closed the connection it replaces.

        Args:
            connection (WebSocketConnection): The connection the user closed.
            new_connection (WebSocketConnection): Its replacement, already open.
        """

        logging.info(
            f"Reconnect for WebSocket {connection.id} abandoned: closed by the user."
        )
        connection.reconnect = False
        connection.is_being_replaced = False
        new_connection.close_initiated = True
        new_connection.close_emitted = True
        new_connection.accepts_requests = False
        new_connection.cancel_scheduled_reconnect()
        try:
            await new_connection.websocket.close()
        except Exception as e:
            logging.error(
                f"Error closing the replacement for WebSocket {connection.id}: {e}"
            )
        if new_connection in self.connections:
            self.connections.remove(new_connection)

        self._forget_connection_streams(new_connection)
        self._forget_connection_streams(connection)
        self._emit_close_event(connection)

    async def _resubscribe_user_streams(
        self,
        old_connection: WebSocketConnection,
        new_connection: WebSocketConnection,
        session_logged_on: bool = False,
    ):
        """Resubscribe all user streams from old_connection to new_connection.

        Each subscription is sent again with the request that opened it and
        moved to the `subscriptionId` the server returns, which can differ
        from the old one. Signature subscriptions do not depend on the
        session; the others are only restored when the session is logged on
        again.

        Args:
            old_connection (WebSocketConnection): The old WebSocket connection.
            new_connection (WebSocketConnection): The new WebSocket connection.
            session_logged_on (bool): Whether the session is logged on again
                on the new connection.
        """

        user_streams = self.user_stream_connections.stream_connections_map
        streams = [s for s, mapped in user_streams.items() if mapped is old_connection]
        if not streams:
            return

        resubscribed = []
        for stream in streams:
            request = old_connection.user_data_requests.get(stream)

            if not (request and request["signed"]) and not session_logged_on:
                logging.warning(
                    f"User data stream {stream} dropped: the session could not be "
                    f"logged on again after reconnecting WebSocket "
                    f"{old_connection.id}."
                )
                continue

            if request is None:
                request = {
                    "payload": {
                        "method": self.user_data_endpoints.user_data_stream_subscribe,
                        "params": {},
                    },
                    "signer": None,
                    "signed": False,
                    "api_key": False,
                }

            new_stream = await self._replay_user_data_subscription(
                request, new_connection
            )
            if new_stream is None:
                logging.warning(
                    f"User data stream {stream} dropped: it could not be "
                    f"subscribed again after reconnecting WebSocket "
                    f"{old_connection.id}."
                )
                continue

            resubscribed.append((stream, new_stream, request))

        # Every old id is released before the new ids are taken, so an id that
        # moved onto another one's old value is never overwritten.
        handles = {}
        for stream in streams:
            user_streams.pop(stream, None)
            handles[stream] = self.user_stream_handles.pop(stream, [])

        for stream, new_stream, request in resubscribed:
            user_streams[new_stream] = new_connection
            new_connection.user_data_requests[new_stream] = request
            new_connection.stream_callback_map[new_stream] = (
                old_connection.stream_callback_map.get(stream, [])
            )
            new_connection.response_types[new_stream] = (
                old_connection.response_types.get(stream)
            )
            for handle in handles[stream]:
                handle._stream = new_stream
            if handles[stream]:
                self.user_stream_handles[new_stream] = handles[stream]

            if new_stream != stream:
                logging.info(
                    f"User data stream {stream} is subscription {new_stream} "
                    f"on the reconnected WebSocket {new_connection.id}."
                )

    async def _replay_user_data_subscription(
        self, request: dict, connection: WebSocketConnection
    ) -> Optional[Union[str, int]]:
        """Send a user data subscription request again on a connection.

        Args:
            request (dict): The stored subscription request.
            connection (WebSocketConnection): The connection to subscribe on.

        Returns:
            Optional[Union[str, int]]: The new `subscriptionId`, or None when
                the subscription failed.
        """

        payload = {}

        try:
            websocket_options = WebsocketApiOptions(
                signer=request["signer"],
                api_key=request["api_key"],
                is_signed=request["signed"],
                skip_auth=not request["signed"],
            )
            payload = ws_api_payload(
                self.configuration,
                copy.deepcopy(request["payload"]),
                websocket_options,
            )

            future = await WebSocketCommon.send_message(self, payload, connection)
            response = await asyncio.wait_for(future, timeout=self._request_timeout())
            result = response.get("result")
            if not isinstance(result, dict) or "subscriptionId" not in result:
                raise ValueError(response.get("error") or response)
        except Exception as e:
            if isinstance(e, asyncio.TimeoutError):
                e = TimeoutError(f"no response to {request['payload'].get('method')}")
            connection.pending_request.pop(payload.get("id"), None)
            logging.error(
                f"User data resubscription failed for connection "
                f"{connection.id}: {e}"
            )
            self._emit_connection_event(connection, "error", e)
            return None

        return result["subscriptionId"]

    def _remember_user_data_subscription(
        self,
        connection: WebSocketConnection,
        response: dict,
        request: Optional[dict],
    ) -> None:
        """Keep the request behind a user data subscription for reconnects.

        Args:
            connection (WebSocketConnection): The connection that subscribed.
            response (dict): The server response to the subscription.
            request (Optional[dict]): The request to replay, or None when the
                message was not a user data subscription.
        """

        if request is None or not isinstance(response, dict):
            return

        result = response.get("result")
        if not isinstance(result, dict) or "subscriptionId" not in result:
            return

        subscription_id = result["subscriptionId"]
        connection.user_data_requests[subscription_id] = request
        self.user_data_subscribe_connections[subscription_id] = connection

    def _user_data_request(
        self,
        payload: Dict,
        signer: Optional[Signers],
        signed: bool,
        api_key: Optional[bool],
    ) -> Optional[dict]:
        """Copy a user data subscription request before it is sent.

        Args:
            payload (Dict): The unsigned request payload.
            signer (Optional[Signers]): Signer used for the request.
            signed (bool): Whether the request is signed.
            api_key (Optional[bool]): Whether the request carries the API key.

        Returns:
            Optional[dict]: The request to store, or None when the payload is
                not a user data subscription.
        """

        subscribe_method = getattr(
            self.user_data_endpoints, "user_data_stream_subscribe", None
        )
        if not isinstance(subscribe_method, str) or not str(
            payload.get("method", "")
        ).startswith(subscribe_method):
            return None

        request_payload = copy.deepcopy(payload)
        for key in ("id", "timestamp", "signature"):
            request_payload.get("params", {}).pop(key, None)

        return {
            "payload": request_payload,
            "signer": signer,
            "signed": signed,
            "api_key": api_key,
        }

    def _user_data_unsubscribe_params(self, payload: Dict) -> Optional[dict]:
        """Copy the params of a user data unsubscribe request before it is sent.

        Args:
            payload (Dict): The unsigned request payload.

        Returns:
            Optional[dict]: The request params, or None when the payload is not
                a user data unsubscribe request.
        """

        unsubscribe_method = getattr(
            self.user_data_endpoints, "user_data_stream_unsubscribe", None
        )
        if not isinstance(unsubscribe_method, str) or (
            payload.get("method") != unsubscribe_method
        ):
            return None

        return dict(payload.get("params") or {})

    def _forget_user_data_streams(
        self, connection: WebSocketConnection, streams: list
    ) -> None:
        """Forget user data streams the server no longer sends on a connection.

        Args:
            connection (WebSocketConnection): The connection the streams were on.
            streams (list): The subscription IDs to forget.
        """

        for stream in streams:
            self.user_stream_connections.stream_connections_map.pop(stream, None)
            self.user_stream_handles.pop(stream, None)
            connection.stream_callback_map.pop(stream, None)
            connection.response_types.pop(stream, None)
            connection.user_data_requests.pop(stream, None)

    def _forget_unsubscribed_user_data(
        self, connection: WebSocketConnection, params: Optional[dict]
    ) -> None:
        """Forget the user data streams closed by a `userDataStream.unsubscribe`.

        Without a `subscriptionId` the server closes every subscription of the
        connection, so they must not be subscribed again on a reconnect.

        Args:
            connection (WebSocketConnection): The connection that unsubscribed.
            params (Optional[dict]): The params from
                `_user_data_unsubscribe_params`, or None when the message was
                not a user data unsubscribe request.
        """

        if params is None:
            return

        subscription_id = params.get("subscription_id", params.get("subscriptionId"))
        user_streams = self.user_stream_connections.stream_connections_map
        streams = [
            stream
            for stream, mapped in user_streams.items()
            if mapped is connection
            and (subscription_id is None or str(stream) == str(subscription_id))
        ]
        self._forget_user_data_streams(connection, streams)

    def _forget_session_user_data(self, connection: WebSocketConnection) -> None:
        """Forget the user data streams closed by a `session.logout`.

        The logout closes the `userDataStream.subscribe` subscriptions of the
        connection but keeps the signature ones.

        Args:
            connection (WebSocketConnection): The connection that logged out.
        """

        user_streams = self.user_stream_connections.stream_connections_map
        streams = [
            stream
            for stream, mapped in user_streams.items()
            if mapped is connection
            and not connection.user_data_requests.get(stream, {}).get("signed")
        ]
        self._forget_user_data_streams(connection, streams)

    def stream_messages(self, method: str, streams: list[str]) -> list[dict]:
        """Build the messages that subscribe to or unsubscribe from streams.

        Args:
            method (str): Either `SUBSCRIBE` or `UNSUBSCRIBE`.
            streams (list[str]): The streams to subscribe to or unsubscribe from.

        Returns:
            list[dict]: One `{"command": ..., "value": <stream>}` message per stream
                for signed streams, otherwise a single `{"method": ..., "params": [...]}`
                message.
        """

        if self.signed:
            return [{"command": method, "value": stream} for stream in streams]

        return [
            {
                "method": method,
                "params": streams,
                "id": (
                    get_random_int()
                    if getattr(self, "id_strict_int", False)
                    else get_uuid()
                ),
            }
        ]

    async def _resubscribe_global_streams(
        self, old_connection: WebSocketConnection, new_connection: WebSocketConnection
    ):
        """Resubscribe all global streams from old_connection to new_connection.

        Args:
            old_connection (WebSocketConnection): The old WebSocket connection.
            new_connection (WebSocketConnection): The new WebSocket connection.
        """

        streams = [
            stream
            for stream, conn in list(
                self.stream_connections.stream_connections_map.items()
            )
            if conn == old_connection and isinstance(stream, str)
        ]

        if not streams:
            return

        for json_msg in self.stream_messages("SUBSCRIBE", streams):
            await self.send_message(json_msg, new_connection)

        for stream in streams:
            self.stream_connections.stream_connections_map[stream] = new_connection
            new_connection.stream_callback_map[stream] = (
                old_connection.stream_callback_map.get(stream)
            )
            new_connection.response_types[stream] = old_connection.response_types.get(
                stream
            )

    async def session_re_log_on(self, request, connection: WebSocketConnection) -> bool:
        """Log the session on again on a renewed connection.

        Args:
            request (dict): The original `session.logon` request.
            connection (WebSocketConnection): WebSocket connection object.

        Returns:
            bool: Whether the session is logged on.
        """

        if not request:
            return False

        if connection.is_session_log_on:
            return True

        # Keep the request so a later reconnect can log on again, even if
        # this attempt fails.
        connection.session_logon_request = request

        params = {
            k: v
            for k, v in request["params"].items()
            if k not in ("timestamp", "signature")
        }
        data = {"method": request["method"], "params": params}
        payload = {}

        try:
            signer = Signers.get_signer(
                self.configuration.private_key,
                self.configuration.private_key_passphrase,
            )
            websocket_options = WebsocketApiOptions(
                signer=signer, api_key=True, is_signed=True, skip_auth=False
            )
            payload = ws_api_payload(self.configuration, data, websocket_options)

            future = await WebSocketCommon.send_message(self, payload, connection)
            response = await asyncio.wait_for(future, timeout=self._request_timeout())
            if response.get("status") != 200:
                raise ValueError(response.get("error") or response)
        except Exception as e:
            if isinstance(e, asyncio.TimeoutError):
                e = TimeoutError("no response to session.logon")
            connection.pending_request.pop(payload.get("id"), None)
            logging.error(
                f"Session re-logon failed for connection {connection.id}: {e}"
            )
            self._emit_connection_event(connection, "error", e)
            return False

        connection.is_session_log_on = True
        return True

    async def close_connection(
        self,
        connection: Optional[WebSocketConnection] = None,
        close_session: bool = True,
    ):
        """Close the WebSocket connection.

        Args:
            connection (Optional[WebSocketConnection]): WebSocket connection object to close.
                Closing a connection that is being replaced also abandons its
                replacement.
            close_session (bool): Whether to close the aiohttp session. When a
                single connection is closed, the session is only closed once
                no other connection is using it.
        """

        if len(self.connections) == 0:
            logging.warning("No WebSocket connections to close.")
        elif connection:
            await self._close_one(connection)
        else:
            for pooled_connection in self.connections[:]:
                await self._close_one(pooled_connection)

        session_in_use = connection is not None and len(self.connections) > 0
        if close_session and self.session is not None and not session_in_use:
            await self.session.close()
            self.session = None

    async def _close_one(self, connection: WebSocketConnection) -> None:
        """Close a single connection and stop its background tasks.

        Args:
            connection (WebSocketConnection): The connection to close.
        """

        user_initiated = not (
            connection.reconnect or connection.closing_after_replacement
        )

        try:
            if user_initiated:
                connection.close_initiated = True
            connection.cancel_scheduled_reconnect()

            await connection.websocket.close()
            logging.info(f"WebSocket {connection.id} closed.")
            if connection in self.connections:
                self.connections.remove(connection)
        except Exception as e:
            logging.error(f"Error closing WebSocket {connection.id}: {e}")

        if user_initiated:
            self._forget_connection_streams(connection)


class WebSocketStreamBase(WebSocketCommon):
    def __init__(
        self,
        configuration: ConfigurationWebSocketStreams,
        id_strict_int: Optional[bool] = False,
        url_paths: Optional[str] = None,
        signed: Optional[bool] = False,
    ):
        """Initialize the WebSocketStreamBase class.

        Args:
            configuration (ConfigurationWebSocketStreams): Configuration object.
            id_strict_int (Optional[bool]): Whether to use strict integer IDs.
            url_paths (Optional[str]): URL paths for the WebSocket connection.
            signed (Optional[bool]): Whether the streams require a signed connection.
        """

        if (
            not signed
            and configuration.stream_url
            and not configuration.stream_url.endswith("stream")
        ):
            configuration.stream_url = configuration.stream_url + "/stream"
        super().__init__(configuration)
        self.configuration = configuration
        self.id_strict_int = id_strict_int
        self.url_paths = url_paths
        self.signed = signed
        self.signer = (
            Signers.get_signer(
                configuration.private_key, configuration.private_key_passphrase
            )
            if signed and configuration.private_key
            else None
        )

    def sign_stream_url(self, url: str) -> str:
        """Append a freshly signed query string to a signed streams URL.

        Args:
            url (str): The WebSocket URL to sign.

        Returns:
            str: The URL with the `random`, `recvWindow`, `timestamp` and `signature` query parameters.
        """

        query = urlencode(
            {
                "random": secrets.token_hex(16),
                "recvWindow": 30000,
                "timestamp": get_timestamp(),
            }
        )
        signature = get_signature(self.configuration, query, self.signer)
        return f"{url}?{query}&signature={quote(signature, safe='')}"

    @staticmethod
    def parse_signed_stream_message(data: dict) -> dict:
        """Convert a signed streams data push to the stream message format.

        Signed streams push `{"type": "DATA", "topic": ..., "data": ...}`, where
        `data` may be a JSON string; any other message is returned unchanged.

        Args:
            data (dict): The received message.

        Returns:
            dict: `{"stream": <topic>, "data": <payload>}` for data pushes, otherwise `data`.
        """

        if (
            not isinstance(data, dict)
            or data.get("type") != "DATA"
            or "topic" not in data
        ):
            return data

        payload = data.get("data")
        if isinstance(payload, str):
            try:
                payload = json.loads(payload)
            except ValueError:
                pass
        return {"stream": data["topic"], "data": payload}

    async def init_connection(
        self,
        url,
        configuration: ConfigurationWebSocketStreams,
        url_path: Optional[str] = None,
        ws_id: Optional[Union[str, int]] = None,
    ):
        """Initialize a WebSocket connection, signing the URL for signed streams.

        The URL is signed on every call, so reconnects never reuse an expired signature.

        Args:
            url (str): WebSocket URL.
            configuration (ConfigurationWebSocketStreams): Configuration object.
            url_path (Optional[str]): Optional URL path for the connection.
            ws_id (Optional[Union[str, int]]): Optional WebSocket ID for the connection.
        """

        if self.signed:
            url = self.sign_stream_url(url)
        await super().init_connection(url, configuration, url_path, ws_id)

    async def create_connection(self):
        """Create a WebSocket connection.

        Returns:
            WebSocketConnection: The created WebSocket connection.
        """

        return await self.connect(
            self.configuration.stream_url, self.configuration, url_paths=self.url_paths
        )

    async def subscribe(
        self,
        streams: list[str],
        response_model: Optional[Type[T]] = None,
        stream_url: Optional[str] = None,
    ):
        """Subscribe to a list of streams.

        Args:
            streams (list[str]): List of streams to subscribe to.
            response_model (Optional[Type[T]]): Model used to parse the payloads.
            stream_url (Optional[str]): URL path for the subscription
        """

        if not streams:
            logging.warning("No streams to subscribe to.")
            return

        if isinstance(streams, str):
            streams = [streams]

        if len(self.connections) == 0 and len(self.reconnect_tasks) == 0:
            await self.close_connection(close_session=True)
            raise ValueError("No WebSocket connections available.")

        if not self._request_connections():
            logging.warning("No available WebSocket connections for subscription.")
            return

        streams = [
            stream
            for stream in streams
            if stream not in self.stream_connections.stream_connections_map
        ]

        grouped = self._group_streams_by_connection(streams, stream_url)

        for connection, connection_streams in grouped:
            logging.info(
                f"Subscribing to streams on WebSocket {connection.id}: "
                f"{connection_streams}"
            )
            await asyncio.sleep(SUBSCRIBE_MESSAGE_DELAY_SECONDS)
            for json_msg in self.stream_messages("SUBSCRIBE", connection_streams):
                await self.send_message(json_msg, connection)

            for stream in connection_streams:
                self.stream_connections.stream_connections_map[stream] = connection
                connection.stream_callback_map.update({stream: []})
                connection.response_types.update({stream: response_model})

    def _group_streams_by_connection(
        self,
        streams: list[str],
        stream_url: Optional[str] = None,
    ) -> list[tuple[WebSocketConnection, list[str]]]:
        """Assign streams to connections, grouped so each is sent one message.

        Args:
            streams (list[str]): The streams to assign.
            stream_url (Optional[str]): Only consider connections serving this
                URL path.

        Returns:
            list[tuple[WebSocketConnection, list[str]]]: Each target connection
                with the streams assigned to it, in assignment order.
        """

        candidates = self._request_connections(stream_url)

        if not candidates:
            logging.warning(f"No matching connection found for streams: {streams}")
            return []

        grouped: dict[Union[str, int], tuple[WebSocketConnection, list[str]]] = {}

        for stream in streams:
            if self.configuration.mode == WebsocketMode.SINGLE:
                connection = candidates[0]
            else:
                connection = candidates[self.round_robin_index % len(candidates)]
                self.round_robin_index = (self.round_robin_index + 1) % len(candidates)

            grouped.setdefault(connection.id, (connection, []))[1].append(stream)

        return list(grouped.values())

    def on(self, event: str, callback: Callable[[T], None], stream: str) -> None:
        """Set the callback function for incoming messages on a specific stream.

        Args:
            event (str): Event type.
            callback (Callable): Callback function.
            stream (str): Stream name.
        """

        if event != "message":
            raise ValueError(f"Unsupported event: {event}")
        connection = (
            self.stream_connections.stream_connections_map[stream]
            if stream in self.stream_connections.stream_connections_map
            else None
        )

        if connection:
            connection.stream_callback_map[stream].append(callback)
        else:
            logging.warning(f"Stream {stream} not connected.")

    async def unsubscribe(self, streams: list[str]):
        """Unsubscribe from a list of streams.

        Args:
            streams (list[str]): List of streams to unsubscribe from.
        """

        if not streams:
            logging.warning("No streams to unsubscribe to.")
            return

        if self.connections is None or len(self.connections) == 0:
            logging.warning("No WebSocket connections available for unsubscription.")
            return

        if isinstance(streams, str):
            streams = [streams]

        missing_stream = [
            stream
            for stream in streams
            if stream not in self.stream_connections.stream_connections_map
        ]

        if missing_stream:
            logging.warning(f"Stream {missing_stream} is not subscribed.")
            return

        grouped: dict[Union[str, int], tuple[WebSocketConnection, list[str]]] = {}
        for stream in streams:
            connection = self.stream_connections.stream_connections_map.get(stream)
            if connection is None:
                raise ValueError(f"Stream {stream} not connected.")
            grouped.setdefault(connection.id, (connection, []))[1].append(stream)

        for connection, connection_streams in grouped.values():
            for json_msg in self.stream_messages("UNSUBSCRIBE", connection_streams):
                await connection.websocket.send_str(json.dumps(json_msg))

            logging.info(
                f"Unsubscribed from streams on WebSocket {connection.id}: "
                f"{connection_streams}"
            )
            for stream in connection_streams:
                self.stream_connections.stream_connections_map.pop(stream, None)
                connection.stream_callback_map.pop(stream, None)
                connection.response_types.pop(stream, None)

    async def list_subscribe(self) -> dict:
        """List all subscriptions.

        Returns:
            dict: Current subscriptions.
        """

        for connection in self.connections:
            json_msg = {"method": "LIST_SUBSCRIPTIONS", "id": get_uuid()}
            future = await self.send_message(json_msg, connection)
            try:
                response = await asyncio.wait_for(
                    future, timeout=self._request_timeout()
                )
                logging.info(f"Current subscriptions: {response}")
                return response
            except asyncio.TimeoutError:
                connection.pending_request.pop(json_msg["id"], None)
                logging.warning(
                    f"Timeout waiting for response to LIST_SUBSCRIPTIONS for connection {connection.id}"
                )
            except ConnectionError as e:
                logging.warning(
                    f"LIST_SUBSCRIPTIONS failed for connection {connection.id}: {e}"
                )

    async def ping_ws_stream(self, connection: WebSocketConnection):
        """Send a ping message to the WebSocket server.

        Args:
            connection (WebSocketConnection): WebSocket connection object.
        """

        await super().ping(connection)


class WebSocketAPIBase(WebSocketCommon):
    def __init__(
        self,
        configuration: ConfigurationWebSocketAPI,
        user_data_endpoints: Optional[WebsocketApiUserDataEndpoints] = None,
    ):
        super().__init__(configuration, user_data_endpoints)
        self.configuration = configuration

    async def create_connection(self):
        return await self.connect(self.configuration.stream_url, self.configuration)

    async def send_signed_message(
        self,
        payload: Dict,
        signer: Optional[Signers] = None,
        promised: bool = True,
        response_model: Optional[Type[T]] = None,
        api_key: Optional[bool] = False,
        session_logon: Optional[bool] = False,
        session_logout: Optional[bool] = False,
    ) -> WebsocketApiResponse[T]:
        """Send a message to the WebSocket server.

        Args:
            payload (Dict): Payload to send.
            promised (bool): Whether the response is promised.
            response_model (Optional[Type[T]]): Response model.
            api_key (Optional[bool]): Whether to include the API key in the request.
            session_logon (Optional[bool]): Whether the message is for session logon.
            session_logout (Optional[bool]): Whether the message is for session logout.
        Returns:
            WebsocketApiResponse[T]: Response from the server.
        """

        if len(self.connections) == 0 and len(self.reconnect_tasks) == 0:
            await self.close_connection(close_session=True)
            raise ValueError("No WebSocket connections available.")

        connection = self._pick_request_connection()
        if connection is None:
            logging.warning("WebSocket Connection Reconnecting")
            return WebsocketApiResponse(
                data_function=lambda: "Websocket Reconnect", rate_limits=[]
            )

        skip_auth = False if session_logon else connection.is_session_log_on is True
        websocket_options = WebsocketApiOptions(
            signer=signer, api_key=api_key, is_signed=True, skip_auth=skip_auth
        )

        if not self.configuration.return_rate_limits:
            if "params" in payload:
                payload["params"].update({"returnRateLimits": False})
            else:
                payload["params"] = {"returnRateLimits": False}

        user_data_request = self._user_data_request(payload, signer, True, api_key)
        user_data_unsubscribe = self._user_data_unsubscribe_params(payload)
        _payload = ws_api_payload(self.configuration, payload, websocket_options)

        future = await super().send_message(_payload, connection)
        if promised:
            try:
                ws_response = await asyncio.wait_for(
                    future, timeout=self._request_timeout()
                )
                self._remember_user_data_subscription(
                    connection, ws_response, user_data_request
                )
                self._forget_unsubscribed_user_data(connection, user_data_unsubscribe)
                if session_logon:
                    payload["id"] = _payload["id"]
                    connection.is_session_log_on = True
                    connection.session_logon_request = payload
                elif session_logout:
                    connection.is_session_log_on = False
                    connection.session_logon_request = None
                    self._forget_session_user_data(connection)

                return WebsocketApiResponse[T](
                    data_function=lambda: (
                        response_model.model_validate(ws_response)
                        if response_model
                        else ws_response
                    ),
                    rate_limits=(
                        parse_ws_rate_limit_headers(ws_response["rateLimits"])
                        if self.configuration.return_rate_limits
                        else []
                    ),
                )
            except asyncio.TimeoutError:
                connection.pending_request.pop(_payload["id"], None)
                logging.warning(
                    f"Timeout waiting for response to message ID {_payload['id']}"
                )
                return WebsocketApiResponse[T](
                    data_function=lambda: {"error": "timeout"},
                    rate_limits=[],
                )
            except ConnectionClosedError as e:
                logging.warning(
                    f"Connection closed before a response to message ID "
                    f"{_payload['id']}: {e}"
                )
                return WebsocketApiResponse[T](
                    data_function=lambda: {"error": "connection_closed"},
                    rate_limits=[],
                )
            except Exception as e:
                logging.warning(f"Connection with user closed: {e}")
                error_message = e.args[0] if e.args else str(e)

                return WebsocketApiResponse[T](
                    data_function=lambda: {"error": error_message},
                    rate_limits=[],
                )

    async def send_message(
        self,
        payload: Dict,
        promised: bool = True,
        response_model: Optional[Type[T]] = None,
        api_key: Optional[bool] = False,
        session_logon: Optional[bool] = None,
        session_logout: Optional[bool] = None,
    ) -> WebsocketApiResponse[T]:
        """Send a message to the WebSocket server.

        Args:
            payload (Dict): Payload to send.
            promised (bool): Whether the response is promised.
            response_model (Type[T]): Response model.
            api_key (Optional[bool]): Whether to include the API key in the request.
            session_logon (Optional[bool]): Whether the message is for session logon.
            session_logout (Optional[bool]): Whether the message is for session logout.
        Returns:
            WebsocketApiResponse[T]: Response from the server.
        """

        if len(self.connections) == 0 and len(self.reconnect_tasks) == 0:
            await self.close_connection(close_session=True)
            raise ValueError("No WebSocket connections available.")

        connection = self._pick_request_connection()
        if connection is None:
            logging.warning("WebSocket Connection Reconnecting")
            return WebsocketApiResponse(
                data_function=lambda: "Websocket Reconnect", rate_limits=[]
            )

        skip_auth = False if session_logon else connection.is_session_log_on is True

        websocket_options = WebsocketApiOptions(
            api_key=api_key, is_signed=False, skip_auth=skip_auth
        )

        if not self.configuration.return_rate_limits:
            if "params" in payload:
                payload["params"].update({"returnRateLimits": False})
            else:
                payload["params"] = {"returnRateLimits": False}

        user_data_request = self._user_data_request(payload, None, False, api_key)
        user_data_unsubscribe = self._user_data_unsubscribe_params(payload)
        _payload = ws_api_payload(self.configuration, payload, websocket_options)

        future = await super().send_message(_payload, connection)
        if promised:
            try:
                ws_response = await asyncio.wait_for(
                    future, timeout=self._request_timeout()
                )
                self._remember_user_data_subscription(
                    connection, ws_response, user_data_request
                )
                self._forget_unsubscribed_user_data(connection, user_data_unsubscribe)

                if session_logon:
                    payload["id"] = _payload["id"]
                    connection.is_session_log_on = True
                    connection.session_logon_request = payload
                elif session_logout:
                    connection.is_session_log_on = False
                    connection.session_logon_request = None
                    self._forget_session_user_data(connection)

                if response_model and hasattr(response_model, "from_dict"):

                    def data_function():
                        try:
                            return response_model.from_dict(ws_response)
                        except Exception:
                            if self.is_one_of_model(response_model):
                                raise
                            return response_model.model_validate(ws_response)

                elif response_model:

                    def data_function():
                        return response_model.model_validate(ws_response)

                else:

                    def data_function():
                        return ws_response

                return WebsocketApiResponse[T](
                    data_function=data_function,
                    rate_limits=(
                        parse_ws_rate_limit_headers(ws_response["rateLimits"])
                        if self.configuration.return_rate_limits
                        else []
                    ),
                )
            except asyncio.TimeoutError:
                connection.pending_request.pop(_payload["id"], None)
                logging.warning(
                    f"Timeout waiting for response to message ID {_payload['id']}"
                )
                return WebsocketApiResponse[T](
                    data_function=lambda: {"error": "timeout"},
                    rate_limits=[],
                )
            except ConnectionClosedError as e:
                logging.warning(
                    f"Connection closed before a response to message ID "
                    f"{_payload['id']}: {e}"
                )
                return WebsocketApiResponse[T](
                    data_function=lambda: {"error": "connection_closed"},
                    rate_limits=[],
                )
            except Exception as e:
                logging.warning(f"Connection with user closed: {e}")
                error_message = e.args[0] if e.args else str(e)

                return WebsocketApiResponse[T](
                    data_function=lambda: {"error": error_message},
                    rate_limits=[],
                )

    def is_one_of_model(self, model_cls: Type[T]) -> bool:
        """Check if the model is a oneof model.

        Args:
            model_cls (Type[T]): Model class to check.
        Returns:
            bool: True if the model is a oneof model, False otherwise.
        """

        return hasattr(model_cls, "is_oneof_model") and model_cls.is_oneof_model()

    async def ping_ws_api(self, connection: WebSocketConnection):
        """Send a ping message to the WebSocket server.

        Args:
            connection (WebSocketConnection): WebSocket connection object.
        """

        await super().ping(connection)

    async def subscribe_user_data(
        self, id: str, response_model: Optional[Type[T]] = None
    ):
        """Subscribe to user data updates for a specific user.

        Args:
            id (str): User Data ID.
            response_model (Optional[Type[T]]): Pydantic model to validate the response data.
        """
        # Events arrive on the connection that sent the subscription.
        connection = self.user_data_subscribe_connections.pop(id, None)
        if connection not in self.connections:
            connection = self._pick_request_connection() or self.connections[0]
        self.user_stream_connections.stream_connections_map[id] = connection
        connection.stream_callback_map.update({id: []})
        connection.response_types.update({id: response_model})

    def on(self, event: str, callback: Callable[[T], None], id: str) -> None:
        """Set the callback function for incoming messages on a specific ID.

        Args:
            event (str): Event type.
            callback (Callable): Callback function.
            id (str): User Data ID.
        """

        if event != "message":
            raise ValueError(f"Unsupported event: {event}")

        connection = (
            self.user_stream_connections.stream_connections_map[id]
            if id in self.user_stream_connections.stream_connections_map
            else None
        )

        if connection:
            connection.stream_callback_map[id].append(callback)
        else:
            logging.warning(f"Stream {id} not connected.")

    async def unsubscribe(self, id: str):
        """Unsubscribe from a user data ID.

        Args:
            id (str): user data ID to unsubscribe from.
        """

        if self.connections is None or len(self.connections) == 0:
            logging.warning("No user data connections available for unsubscription.")
            return

        if id not in self.user_stream_connections.stream_connections_map:
            logging.warning(f"Stream {id} is not subscribed.")
            return

        connection = (
            self.user_stream_connections.stream_connections_map[id]
            if id in self.user_stream_connections.stream_connections_map
            else None
        )
        if connection:
            self._forget_user_data_streams(connection, [id])
            logging.info(f"Unsubscribed from stream: {id}")
        else:
            raise ValueError(f"Subscription id {id} not connected.")


class RequestStreamHandle(Generic[T]):
    """A wrapper for Request Stream Method.

    :param websocket_base: WebSocket base.
    :param stream: Stream name.
    :param response_model: The Pydantic model to validate the response data.
    """

    def __init__(
        self,
        websocket_base: WebSocketStreamBase or WebSocketAPIBase,
        stream: str,
        response_model: Optional[Type[T]] = None,
    ):
        self._websocket_base = websocket_base
        self._stream = stream
        self._response_model = response_model

    async def unsubscribe(self) -> None:
        if isinstance(self._websocket_base, WebSocketStreamBase):
            await self._websocket_base.unsubscribe(streams=self._stream)
        else:
            await self._websocket_base.unsubscribe(id=self._stream)

    def on(self, event: str, callback: Callable[[T], None]) -> None:
        """Register a callback for the stream's response payloads.

        Args:
            event (str): The stream event to listen for. Only `message` is
                supported. Connection events such as `error` are not stream
                events: register them on the client with `on_connection()`.
            callback (Callable[[T], None]): Callback invoked for each message.

        Raises:
            ValueError: If the provided event is not supported.
        """

        supported_events = {"message"}
        if event not in supported_events:
            raise ValueError(
                f"Unsupported stream event: {event}. "
                f"Supported stream events are: {supported_events}. "
                f"Connection events belong to the connection, not to a stream: "
                f"register {SUPPORTED_CONNECTION_EVENTS} with "
                f"client.on_connection()."
            )
        self._websocket_base.on(event, callback, self._stream)


async def RequestStream(
    websocket_base: WebSocketStreamBase or WebSocketAPIBase,
    stream: str,
    response_model: Optional[Type[T]] = None,
    stream_url: Optional[str] = None,
) -> RequestStreamHandle[T]:
    """Decorator to create a request stream for a specific stream.

    Args:
        websocket_base (WebSocketStreamBase or WebSocketAPIBase): WebSocket base.
        stream (str): Stream name.
        response_model (Type[T], optional): Response model for the stream.
    """

    if isinstance(websocket_base, WebSocketStreamBase):
        await websocket_base.subscribe(
            streams=[stream], response_model=response_model, stream_url=stream_url
        )
        return RequestStreamHandle(websocket_base, stream, response_model)

    await websocket_base.subscribe_user_data(id=stream, response_model=response_model)

    handle = RequestStreamHandle(websocket_base, stream, response_model)
    websocket_base.user_stream_handles.setdefault(stream, []).append(handle)
    return handle
