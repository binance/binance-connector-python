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

from typing import Optional


class Error(Exception):
    pass


class ClientError(Error):
    """Represents an error that occurred in the Connector client."""

    def __init__(
        self, error_message: Optional[str] = None, status_code: Optional[int] = None
    ):
        self.error_message = error_message or "An unexpected error occurred."
        self.status_code = status_code
        super().__init__(self.status_code, self.error_message)


class RequiredError(Error):
    """Represents an error when a required parameter is missing or undefined."""

    def __init__(self, field: str, error_message: Optional[str] = None):
        self.error_message = (
            error_message or f"Required parameter {field} was null or undefined."
        )
        self.field = field
        super().__init__(error_message)


class UnauthorizedError(Error):
    """Represents an error when a client is unauthorized to access a resource."""

    def __init__(
        self, error_message: Optional[str] = None, status_code: Optional[int] = None
    ):
        self.error_message = (
            error_message or "Unauthorized access. Authentication required."
        )
        self.status_code = status_code
        super().__init__(self.status_code, self.error_message)


class ForbiddenError(Error):
    """Represents an error when access to the resource is forbidden."""

    def __init__(
        self, error_message: Optional[str] = None, status_code: Optional[int] = None
    ):
        self.error_message = (
            error_message or "Access to the requested resource is forbidden."
        )
        self.status_code = status_code
        super().__init__(self.status_code, self.error_message)


class TooManyRequestsError(Error):
    """Represents an error when the client is doing too many requests.

    Attributes:
        retry_after (Optional[int]): Seconds to wait before retrying, taken from
            the `Retry-After` response header. `None` when the header is absent
            or not a number of seconds.
    """

    def __init__(
        self,
        error_message: Optional[str] = None,
        status_code: Optional[int] = None,
        retry_after: Optional[int] = None,
    ):
        self.error_message = (
            error_message or "Too many requests. You are being rate-limited."
        )
        self.status_code = status_code
        self.retry_after = retry_after
        super().__init__(self.status_code, self.error_message)


class RateLimitBanError(Error):
    """Represents an error when the client's IP has been banned for exceeding rate
    limits.

    Attributes:
        retry_after (Optional[int]): Seconds the ban still has to run, taken from
            the `Retry-After` response header. `None` when the header is absent
            or not a number of seconds.
    """

    def __init__(
        self,
        error_message: Optional[str] = None,
        status_code: Optional[int] = None,
        retry_after: Optional[int] = None,
    ):
        self.error_message = (
            error_message or "The IP address has been banned for exceeding rate limits."
        )
        self.status_code = status_code
        self.retry_after = retry_after
        super().__init__(self.status_code, self.error_message)


class ServerError(Error):
    """Represents an error when there is an internal server error."""

    def __init__(
        self,
        error_message: Optional[str] = None,
        status_code: Optional[int] = None,
    ):
        self.error_message = error_message or "An internal server error occurred."
        self.status_code = status_code
        super().__init__(error_message)


class NetworkError(Error):
    """Represents an error when a network error occurs."""

    def __init__(self, error_message: Optional[str] = None):
        self.error_message = error_message or "A network error occurred."
        super().__init__(error_message)


class ConnectionClosedError(Error, ConnectionError):
    """Represents a WebSocket request whose connection closed before it was answered."""

    def __init__(self, error_message: Optional[str] = None):
        self.error_message = (
            error_message
            or "The connection closed before a response was received; "
            "the request may still have been executed."
        )
        super().__init__(self.error_message)


class NotFoundError(Error):
    """Represents an error when the requested resource was not found."""

    def __init__(
        self, error_message: Optional[str] = None, status_code: Optional[int] = None
    ):
        self.error_message = error_message or "The requested resource was not found."
        self.status_code = status_code
        super().__init__(self.status_code, self.error_message)


class BadRequestError(Error):
    """Represents an error when a request is invalid or cannot be otherwise served."""

    def __init__(
        self, error_message: Optional[str] = None, status_code: Optional[int] = None
    ):
        self.error_message = (
            error_message or "The request was invalid or cannot be otherwise served."
        )
        self.status_code = status_code
        super().__init__(self.status_code, self.error_message)
