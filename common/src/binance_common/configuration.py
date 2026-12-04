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

import ssl

from typing import Optional, Dict, Union, List
from http.client import HTTPSConnection

from binance_common.constants import (
    DEFAULT_RECONNECT_ATTEMPTS,
    MAX_RECONNECT_ATTEMPTS,
    TimeUnit,
    WebsocketMode,
)
from binance_common.headers import parse_custom_headers
from binance_common.utils import RedactedRepr


class ConfigurationRestAPI(RedactedRepr):
    """
    Configuration for the Binance REST API client.

    Supports:
    - API authentication
    - Keep-Alive
    - Timeout handling
    - Compression (gzip, deflate, br)
    - HTTPS Agent
    - Time Unit
    - Proxy support
    - Retries & Backoff
    - Custom REST headers
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        api_secret: Optional[str] = None,
        base_path: Optional[str] = None,
        timeout: int = 1000,
        proxy: Optional[Dict[str, Union[str, int, Dict[str, str]]]] = None,
        keep_alive: bool = True,
        compression: bool = True,
        retries: int = 3,
        backoff: int = 1000,
        https_agent: Optional[Union[bool, HTTPSConnection]] = None,
        time_unit: Optional[str] = None,
        private_key: Optional[Union[bytes, str]] = None,
        private_key_passphrase: Optional[str] = None,
        custom_headers: Optional[dict[str, Union[str, List[str]]]] = None,
    ):
        """
        Initialize the API configuration.

        Args:
            api_key (Optional[str]): API key for authentication (default: None).
            api_secret (Optional[str]): API secret for authentication (default: None).
            base_path (Optional[str]): Base API URL (default: None).
            timeout (int): Request timeout in milliseconds (default: 1000).
            proxy (Optional[Dict[str, Union[str, int, Dict[str, str]]]]): Proxy settings (default: None).
            keep_alive (bool): Enable Keep-Alive (default: True).
            compression (bool): Enable response compression (default: True).
            retries (int): Number of retry attempts for failed requests (default: 3).
            backoff (int): Delay (ms) between retries (default: 1000).
            https_agent (Optional[Union[bool, HTTPSConnection]]): Custom HTTPS Agent (default: None).
            time_unit (Optional[str]): Time unit for time-based responses (default: None).
            private_key (Optional[Union[bytes, str]]): Private key for authentication (default: None).
            private_key_passphrase (Optional[str]): Passphrase for private key (default: None).
            custom_headers (Optional[dict[str, Union[str, List[str]]]]): Custom REST headers (default: {}).
        """

        self.api_key = api_key
        self.api_secret = api_secret
        self.base_path = base_path
        self.timeout = timeout
        self.proxy = proxy
        self.keep_alive = keep_alive
        self.compression = compression
        self.retries = retries
        self.backoff = backoff
        self.https_agent = https_agent
        self.time_unit = time_unit
        self.private_key = private_key
        self.private_key_passphrase = private_key_passphrase

        self.base_headers = {
            "Accept": "application/json",
            "X-MBX-APIKEY": str(self.api_key) if self.api_key else "",
            **parse_custom_headers(custom_headers if custom_headers else {}),
        }


class ConfigurationWebSocketAPI(RedactedRepr):
    """
    Configuration for the Binance Websocket API client.

    Supports:
    - API authentication
    - Keep-Alive
    - Timeout handling
    - Compression (gzip, deflate, br)
    - HTTPS Agent
    - WebSocket Pool
    - Time Unit
    - Proxy support
    - Session re-logon
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        api_secret: Optional[str] = None,
        private_key: Optional[Union[bytes, str]] = None,
        private_key_passphrase: Optional[str] = None,
        stream_url: Optional[str] = None,
        timeout: int = 5000,
        reconnect_delay: int = 5000,
        reconnect_attempts: int = DEFAULT_RECONNECT_ATTEMPTS,
        compression: int = 0,
        proxy: Optional[Dict[str, Union[str, int, Dict[str, str]]]] = None,
        mode: WebsocketMode = WebsocketMode.SINGLE,
        pool_size: int = 2,
        time_unit: Optional[TimeUnit] = None,
        https_agent: Optional[ssl.SSLContext] = None,
        session_re_logon: Optional[bool] = True,
        return_rate_limits: Optional[bool] = True,
    ):
        """
        Initialize the API configuration.

        Args:
            api_key (Optional[str]): API key for authentication (default: None).
            api_secret (Optional[str]): API secret for authentication (default: None).
            private_key (Optional[Union[bytes, str]]): Private key for authentication (default: None).
            private_key_passphrase (Optional[str]): Passphrase for private key (default: None).
            stream_url (Optional[str]): Base WebSocket API URL (default: None).
            timeout (int): Request timeout in milliseconds (default: 5000).
            reconnect_delay (int): Delay (ms) between reconnections (default: 5000).
            reconnect_attempts (int): How many times to retry a failed reconnect
                before giving up on the connection. Must be between 1 and 10
                (default: 3).
            compression (int): Compression level (default: 0).
            proxy (Optional[Dict[str, Union[str, int, Dict[str, str]]]]): Proxy settings (default: None).
            mode (WebsocketMode): WebSocket mode ("single" or "pool") (default: "single").
            pool_size (int): Number of WebSocket connections in pool (default: 2).
            time_unit (Optional[TimeUnit]): Time unit for time-based responses (default: None).
            https_agent (Optional[ssl.SSLContext]): Custom HTTPS Agent (default: None).
            session_re_logon (Optional[bool]): Enable session re-logon (default: True).
            return_rate_limits (Optional[bool]): Enable rate limits returns (default: True).

        Raises:
            ValueError: If `reconnect_attempts` is outside the supported range.
        """

        if not 1 <= reconnect_attempts <= MAX_RECONNECT_ATTEMPTS:
            raise ValueError(
                f"reconnect_attempts must be between 1 and "
                f"{MAX_RECONNECT_ATTEMPTS}, got {reconnect_attempts}."
            )

        self.api_key = api_key
        self.api_secret = api_secret
        self.private_key = private_key
        self.private_key_passphrase = private_key_passphrase
        self.stream_url = stream_url
        self.timeout = timeout
        self.reconnect_delay = reconnect_delay
        self.reconnect_attempts = reconnect_attempts
        self.compression = compression
        self.proxy = proxy
        self.mode = mode
        self.pool_size = pool_size
        self.time_unit = time_unit
        self.https_agent = https_agent
        self.user_agent = ""
        self.session_re_logon = session_re_logon
        self.return_rate_limits = return_rate_limits


class ConfigurationWebSocketStreams(RedactedRepr):
    """
    Configuration for the Binance Websocket Stream client.

    Supports:
    - Keep-Alive
    - Compression (gzip, deflate, br)
    - HTTPS Agent
    - WebSocket Pool
    - Time Unit
    - Signed streams authentication
    """

    def __init__(
        self,
        stream_url: Optional[str] = None,
        reconnect_delay: int = 5000,
        reconnect_attempts: int = DEFAULT_RECONNECT_ATTEMPTS,
        compression: int = 0,
        proxy: Optional[Dict[str, Union[str, int, Dict[str, str]]]] = None,
        mode: WebsocketMode = WebsocketMode.SINGLE,
        pool_size: int = 2,
        time_unit: Optional[TimeUnit] = None,
        https_agent: Optional[ssl.SSLContext] = None,
        api_key: Optional[str] = None,
        api_secret: Optional[str] = None,
        private_key: Optional[Union[bytes, str]] = None,
        private_key_passphrase: Optional[str] = None,
    ):
        """
        Initialize the Websocket Stream configuration.

        Args:
            stream_url (Optional[str]): Base WebSocket Stream URL (default: None).
            reconnect_delay (int): Delay (ms) between reconnections (default: 5000).
            reconnect_attempts (int): How many times to retry a failed reconnect
                before giving up on the connection. Must be between 1 and 10
                (default: 3).
            compression (int): Compression level (default: 0).
            proxy (Optional[Dict[str, Union[str, int, Dict[str, str]]]]): Proxy settings (default: None).
            mode (WebsocketMode): WebSocket mode ("single" or "pool") (default: "single").
            pool_size (int): Number of WebSocket connections in pool (default: 2).
            time_unit (Optional[TimeUnit]): Time unit for time-based responses (default: None).
            https_agent (Optional[ssl.SSLContext]): Custom HTTPS Agent (default: None).
            api_key (Optional[str]): API key for signed streams (default: None).
            api_secret (Optional[str]): API secret for signed streams (default: None).
            private_key (Optional[Union[bytes, str]]): Private key for signed streams (default: None).
            private_key_passphrase (Optional[str]): Passphrase for private key (default: None).

        Raises:
            ValueError: If `reconnect_attempts` is outside the supported range.
        """

        if not 1 <= reconnect_attempts <= MAX_RECONNECT_ATTEMPTS:
            raise ValueError(
                f"reconnect_attempts must be between 1 and "
                f"{MAX_RECONNECT_ATTEMPTS}, got {reconnect_attempts}."
            )

        self.stream_url = stream_url
        self.reconnect_delay = reconnect_delay
        self.reconnect_attempts = reconnect_attempts
        self.compression = compression
        self.proxy = proxy
        self.mode = mode
        self.pool_size = pool_size
        self.time_unit = time_unit
        self.https_agent = https_agent
        self.api_key = api_key
        self.api_secret = api_secret
        self.private_key = private_key
        self.private_key_passphrase = private_key_passphrase
        self.user_agent = ""
