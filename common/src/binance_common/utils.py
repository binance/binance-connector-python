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

import copy
import hashlib
import hmac
import importlib
import json
import logging
import re
import requests
import requests.adapters
import ssl
import time
import uuid
import warnings

from base64 import b64encode
from collections import OrderedDict
from Crypto.Hash import SHA256
from Crypto.Signature.pkcs1_15 import PKCS115_SigScheme
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
from types import UnionType
from pydantic import BaseModel, Strict
from typing import (
    TYPE_CHECKING,
    Annotated,
    Any,
    Dict,
    Iterator,
    List,
    Optional,
    Type,
    TypeVar,
    Union,
    get_args,
    get_origin,
)
from urllib.parse import quote, urlencode
from urllib3.exceptions import NewConnectionError
from urllib3.util.ssl_ import create_urllib3_context

from binance_common.constants import TimeUnit
from binance_common.errors import (
    BadRequestError,
    ClientError,
    ForbiddenError,
    NetworkError,
    NotFoundError,
    RateLimitBanError,
    ServerError,
    TooManyRequestsError,
    UnauthorizedError,
)
from binance_common.models import (
    ApiResponse,
    RateLimit,
    WebsocketApiOptions,
    WebsocketApiRateLimit,
)
from binance_common.signature import Signers

if TYPE_CHECKING:
    # Imported for annotations only: `configuration` imports `RedactedRepr` from
    # here, so importing it back at runtime would be a circular import.
    from binance_common.configuration import (
        ConfigurationRestAPI,
        ConfigurationWebSocketAPI,
    )

T = TypeVar("T", bound=BaseModel)

_relaxed_models: set = set()

# The only scalars whose strict typing is relaxed. Membership is an equality check, which
# for types means identity, so `bool` is excluded even though it subclasses `int`.
_RELAXED_SCALARS = (str, int)


class CustomHTTPSAdapter(requests.adapters.HTTPAdapter):
    """A custom HTTPS adapter that supports SSLContext (including certificate pinning)."""

    def __init__(self, ssl_context: Optional[ssl.SSLContext] = None, **kwargs):
        self.ssl_context = ssl_context or create_urllib3_context()
        super().__init__(**kwargs)

    def init_poolmanager(self, *args, **kwargs):
        """Initialize the connection pool with custom SSL context."""
        kwargs["ssl_context"] = self.ssl_context
        super().init_poolmanager(*args, **kwargs)

    def proxy_manager_for(self, *args, **kwargs):
        """Ensure proxy support is also handled with the SSL context."""
        kwargs["ssl_context"] = self.ssl_context
        return super().proxy_manager_for(*args, **kwargs)


def mount_https_agent(session: requests.Session, https_agent: Any) -> None:
    """Mount the adapter for `https_agent` on a session, once.

    Args:
        session (requests.Session): The session to send requests with.
        https_agent (Any): The `https_agent` set on the configuration.
    """

    current = session.adapters.get("https://")
    if getattr(current, "binance_https_agent", None) is https_agent:
        return

    if isinstance(https_agent, ssl.SSLContext):
        https_adapter = CustomHTTPSAdapter(https_agent)
    else:
        https_adapter = requests.adapters.HTTPAdapter()
    https_adapter.binance_https_agent = https_agent

    session.mount("https://", https_adapter)
    session.mount("http://", https_adapter)

    if hasattr(current, "binance_https_agent"):
        current.close()


def hmac_hashing(api_secret: str, payload: str) -> str:
    """Generates an HMAC-SHA256 hash of the provided payload using the given API secret.

    Args:
        api_secret (str): The API secret to use for the HMAC-SHA256 hashing.
        payload (str): The payload to hash.

    Returns:
        str: The hexadecimal HMAC-SHA256 hash of the payload.
    """

    m = hmac.new(api_secret.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256)
    return m.hexdigest()


def clean_none_value(d: dict) -> dict:
    """Removes any `None` values from the input dictionary `d` and returns a new
    dictionary with only non-`None` values.

    Args:
        d (dict): The input dictionary to clean.

    Returns:
        dict: A new dictionary with only non-`None` values from the input dictionary.
    """

    if isinstance(d, Enum):
        return d.value
    elif isinstance(d, dict):
        out = {}
        for k, v in d.items():
            cleaned = clean_none_value(v)
            if cleaned not in (None, {}, []):
                out[k] = cleaned
        return out
    elif isinstance(d, list):
        out_list = []
        for item in d:
            cleaned_item = clean_none_value(item)
            if cleaned_item not in (None, {}, []):
                out_list.append(cleaned_item)
        return out_list
    elif hasattr(d, "__dict__"):
        return clean_none_value(d.__dict__)
    else:
        return d


def get_timestamp() -> int:
    """Returns the current timestamp in milliseconds."""

    return int(time.time() * 1000)


def get_iso_8601() -> str:
    """Returns the current timestamp in ISO 8601 format"""

    return (
        datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.")
        + f"{datetime.now(timezone.utc).microsecond // 1000:03d}Z"
    )


def snake_to_camel(snake_str: str) -> str:
    """Converts a snake_case string to camelCase.

    Args:
        snake_str (str): The snake_case string to convert.
    Returns:
        str: The converted camelCase string.
    """

    parts = snake_str.split("_")
    return parts[0] + "".join(word.capitalize() for word in parts[1:])


def make_serializable(val) -> Union[dict, list, str, int, float, bool]:
    """Converts a value to a serializable format.

    Args:
        val: The value to convert.
    Returns:
        The converted value, which can be a dictionary, list, or the original value if it is already serializable.
    """

    if isinstance(val, list):
        return [v.__dict__ if hasattr(v, "__dict__") else v for v in val]
    if isinstance(val, bool):
        return str(val).lower()
    if isinstance(val, Decimal):
        return format(val, "f")
    if isinstance(val, (int, float)):
        return str(val)
    if isinstance(val, Enum):
        return val.value
    if hasattr(val, "__dict__"):
        return transform_query(val.__dict__)
    return val


def transform_query(
    data: Union[dict, list, str, int, float, bool],
) -> Union[dict, list, str, int, float, bool]:
    """Recursively transform keys to camelCase and values to serializable.

    Args:
        data (Union[dict, list, str, int, float, bool]): The data to transform.
    Returns:
        Union[dict, list, str, int, float, bool]: The transformed data.
    """

    if isinstance(data, dict):
        return {snake_to_camel(k): transform_query(v) for k, v in data.items()}
    elif isinstance(data, list):
        return [transform_query(v) for v in data]
    elif isinstance(data, int) and not isinstance(data, bool):
        return data
    else:
        return make_serializable(data)


def encoded_string(query: str) -> str:
    """Encodes the given query string.

    Args:
        query (str): The query string to encode.

    Returns:
        str: The encoded query string.
    """

    query = transform_query(query)
    query = {
        snake_to_camel(k): (
            json.dumps(make_serializable(v), separators=(",", ":"))
            if isinstance(v, (dict, list))
            else make_serializable(v)
        )
        for k, v in query.items()
    }
    return urlencode(query, True)


def is_one_of_model(model_cls: Type[BaseModel]) -> bool:
    """Checks if the given model class is a one-of model.

    Args:
        model_cls (Type[BaseModel]): The model class to check.
    Returns:
        bool: True if the model class is a one-of model, False otherwise.
    """

    return hasattr(model_cls, "is_oneof_model") and model_cls.is_oneof_model()


def get_uuid() -> str:
    """Returns a new universally unique identifier (UUID) as a string."""

    return str(uuid.uuid4())


def get_random_int() -> int:
    """Generates a random alphanumeric string of the specified length.

    Returns:
        int: A random integer derived from a UUID.
    """

    return int(uuid.uuid4().int >> 96)


def validate_time_unit(time_unit: Optional[str]) -> Optional[str]:
    """Validates the time unit against the defined TimeUnit constants.

    :param time_unit: The time unit to validate.
    :return: The validated time unit if valid, or None if time_unit is None.
    :raises ValueError: If the time unit is not valid.
    """

    if time_unit is None:
        return None

    if time_unit not in TimeUnit._value2member_map_:
        valid_values = ", ".join(TimeUnit._value2member_map_.keys())
        raise ValueError(f"time_unit must be one of {valid_values}")

    return time_unit


def get_signature(
    configuration: Union["ConfigurationWebSocketAPI", "ConfigurationRestAPI"],
    payload: dict,
    signer: Optional[Signers] = None,
) -> str:
    if configuration.api_secret:
        return hmac_hashing(configuration.api_secret, payload)
    elif configuration.private_key:
        if not signer:
            raise ValueError(
                "Signer must be provided when using private_key for signing."
            )
        elif isinstance(signer, PKCS115_SigScheme):
            digest = SHA256.new(payload.encode("utf-8"))
            return b64encode(signer.sign(digest)).decode("utf-8")
        else:
            return b64encode(signer.sign(payload.encode("utf-8"))).decode("utf-8")
    else:
        raise ValueError(
            "Either 'api_secret' or 'private_key' must be provided for signed requests."
        )


def web3_signature(
    config: "ConfigurationRestAPI",
    method: str,
    path: str,
    encoded_payload: str,
    timestamp: str,
    body: Optional[dict] = None,
    signer: Optional[Signers] = None,
) -> str:
    """Generate a signature for web3 requests

    :param config: The configuration object containing the necessary information for sending the request.
    :param method: The HTTP method to use (e.g. "GET", "POST", etc.).
    :param path: The API endpoint path.
    :param encoded_payload: The request payload.
    :param timestamp: The current timestamp in ISO 8601 format.
    :param body: The body data to send with the request.
    :param signer: setup RSA or ED25519 API Keys
    """

    method = method.upper()
    cleaned_body = clean_none_value(body) if body else None
    body_str = json.dumps(cleaned_body, separators=(",", ":")) if cleaned_body else ""
    pre_hash = (
        f"{timestamp}{method}/build{path}?{encoded_payload}{body_str}"
        if encoded_payload
        else f"{timestamp}{method}/build{path}{encoded_payload}{body_str}"
    )

    if config.api_secret:
        return b64encode(
            hmac.new(
                config.api_secret.encode("utf-8"),
                pre_hash.encode("utf-8"),
                hashlib.sha256,
            ).digest()
        ).decode("utf-8")

    return get_signature(config, pre_hash, signer)


def should_retry_request(
    error, method: Optional[str] = None, retries_left: Optional[int] = None
) -> bool:
    """Determines whether a request should be retried based on the error.

    :param error: The error object to check.
    :param method: The HTTP method of the request (optional).
    :param retries_left: The number of retries left (optional).
    :return: True if the request should be retried, False otherwise.
    """

    retriable_methods = ["GET", "DELETE"]
    retriable_status_codes = [500, 502, 503, 504]

    if retries_left is None or retries_left <= 0:
        return False

    if method is None or method.upper() not in retriable_methods:
        return False

    if not hasattr(error, "response") or error.response is None:
        return method.upper() == "GET" or request_not_sent(error)

    status = getattr(error.response, "status_code", 0)
    return status in retriable_status_codes


def request_not_sent(error) -> bool:
    """Determines whether a failed request never reached the server.

    :param error: The error raised by the request.
    :return: True if the connection could not be established, False otherwise.
    """

    if isinstance(error, requests.ConnectTimeout):
        return True

    reason = getattr(error.args[0], "reason", None) if error.args else None
    return isinstance(error, requests.ConnectionError) and isinstance(
        reason, NewConnectionError
    )


def strip_strict_types(annotation: Any) -> Any:
    """Rebuilds a type annotation with the ``Strict()`` marker removed from ``str`` and ``int``.

    Args:
        annotation (Any): The annotation to rewrite.

    Returns:
        Any: The annotation without strict ``str``/``int`` markers, or the annotation itself when
        it holds none.
    """

    args = get_args(annotation)

    if not args:
        return annotation

    origin = get_origin(annotation)

    if origin is Annotated:
        base = strip_strict_types(args[0])
        metadata = [
            item
            for item in args[1:]
            if not (base in _RELAXED_SCALARS and isinstance(item, Strict))
        ]
        return Annotated[tuple([base, *metadata])] if metadata else base

    relaxed_args = tuple(strip_strict_types(arg) for arg in args)

    if origin is Union or origin is UnionType:
        return Union[relaxed_args]

    try:
        return origin[relaxed_args]
    except TypeError:  # an origin that cannot be rebuilt is left as it is
        return annotation


def iter_nested_models(annotation: Any) -> Iterator[Type[BaseModel]]:
    """Yields every pydantic model reachable from an annotation.

    Args:
        annotation (Any): The annotation to walk.

    Yields:
        Type[BaseModel]: Each model found in the annotation, at any nesting depth.
    """

    pending = [annotation]

    while pending:
        current = pending.pop()

        if isinstance(current, type) and issubclass(current, BaseModel):
            yield current

        pending.extend(get_args(current))


def relax_model_strictness(model_cls: Type[BaseModel]) -> None:
    """Removes strict ``str``/``int`` typing from a model and every model nested in it, in place.

    Args:
        model_cls (Type[BaseModel]): The model to relax.
    """

    if not (isinstance(model_cls, type) and issubclass(model_cls, BaseModel)):
        return

    if model_cls in _relaxed_models:
        return

    _relaxed_models.add(model_cls)

    model_cls.model_config = {**model_cls.model_config, "coerce_numbers_to_str": True}

    for field in model_cls.model_fields.values():
        field.annotation = strip_strict_types(field.annotation)

        if field.annotation in _RELAXED_SCALARS:
            field.metadata = [
                item for item in field.metadata if not isinstance(item, Strict)
            ]

        for nested in iter_nested_models(field.annotation):
            relax_model_strictness(nested)

    model_cls.model_rebuild(force=True)


def send_request(
    session: requests.Session,
    configuration: "ConfigurationRestAPI",
    method: str,
    path: str,
    payload: Optional[dict] = None,
    body: Optional[dict] = None,
    time_unit: Optional[str] = None,
    response_model: Optional[Type[T]] = None,
    is_signed: bool = False,
    signer: Optional[Signers] = None,
) -> ApiResponse[T]:
    """Sends an HTTP request with the specified configuration, method, path, and
    optional payload and time unit.

    The `send_request` function is responsible for sending an HTTP request with the provided parameters.
    It handles retries, error handling, and response processing. The function takes the following parameters:

    - `configuration`: The configuration object containing the necessary information for sending the request.
    - `method`: The HTTP method to use (e.g. "GET", "POST", etc.).
    - `path`: The API endpoint path.
    - `payload`: The request payload (optional).
    - `body`: The body data to send with the request (optional).
    - `time_unit`: The time unit for the `X-MBX-TIME-UNIT` header (optional).
    - `response_model`: The response model to use for deserializing the response (optional).
    - `is_signed`: A boolean indicating whether the request should be signed (optional).
    - `signer`: The signer to use for signing the request (optional).

    The function returns the JSON response from the server, or raises an appropriate exception if an error occurs.
    """

    if payload is None:
        payload = {}

    headers = configuration.base_headers.copy()

    if time_unit:
        headers["X-MBX-TIME-UNIT"] = time_unit

    if configuration.compression:
        headers["Accept-Encoding"] = "gzip, deflate, br"

    url = f"{configuration.base_path}{path}"
    retries = configuration.retries if configuration else 0
    backoff = configuration.backoff / 1000 if configuration else 1
    timeout = configuration.timeout / 1000 if configuration else 10
    proxies = (
        parse_proxies(configuration.proxy)
        if configuration and configuration.proxy
        else None
    )

    if configuration.https_agent:
        mount_https_agent(session, configuration.https_agent)

    if not configuration.keep_alive:
        headers["Connection"] = "close"

    attempt = 0

    while attempt <= retries:
        request_payload = payload

        # Signed per attempt, so a retry gets a fresh timestamp unless the caller set one.
        if is_signed:
            cleaned_payload = dict(clean_none_value(payload))
            if body:
                cleaned_payload.update(clean_none_value(body))
            if "timestamp" not in cleaned_payload:
                cleaned_payload["timestamp"] = get_timestamp()
            query_string = encoded_string(cleaned_payload)
            cleaned_payload["signature"] = get_signature(
                configuration, query_string, signer
            )
            request_payload = cleaned_payload

        try:
            response = session.request(
                method=method,
                url=url,
                params=encoded_string(clean_none_value(request_payload)),
                headers=headers,
                timeout=timeout,
                proxies=proxies,
                data=encoded_string(clean_none_value(body)) if body else None,
            )

            if response.status_code >= 400:
                status = response.status_code
                data = {}
                if response.headers.get("Content-Type", "").startswith(
                    "application/json"
                ):
                    try:
                        parsed_error = response.json()
                    except ValueError:
                        pass
                    else:
                        if isinstance(parsed_error, dict):
                            data = parsed_error

                if status == 400:
                    raise BadRequestError(
                        error_message=data.get("msg"), status_code=data.get("code")
                    )
                elif status == 401:
                    raise UnauthorizedError(
                        error_message=data.get("msg"), status_code=data.get("code")
                    )
                elif status == 403:
                    raise ForbiddenError(
                        error_message=data.get("msg"), status_code=data.get("code")
                    )
                elif status == 404:
                    raise NotFoundError(
                        error_message=data.get("msg"), status_code=data.get("code")
                    )
                elif status == 418:
                    raise RateLimitBanError(
                        error_message=data.get("msg"),
                        status_code=data.get("code"),
                        retry_after=parse_retry_after(response.headers),
                    )
                elif status == 429:
                    raise TooManyRequestsError(
                        error_message=data.get("msg"),
                        status_code=data.get("code"),
                        retry_after=parse_retry_after(response.headers),
                    )
                elif 500 <= status < 600:
                    retries_left = retries - attempt
                    attempt += 1

                    if should_retry_request(
                        requests.HTTPError(response=response), method, retries_left
                    ):
                        time.sleep(backoff * attempt)
                        continue

                    raise ServerError(
                        error_message=f"Server error: {status}", status_code=status
                    )
                else:
                    raise ClientError(error_message=data.get("msg"))

            parsed = json.loads(response.text)
            is_list = isinstance(parsed, list)
            is_oneof = is_one_of_model(response_model)
            is_flat_list = is_list and (
                len(parsed) == 0
                or (not isinstance(parsed[0], list) if is_list else False)
            )

            if (is_list and not is_flat_list) or not response_model:

                def data_function():
                    return parsed

            elif is_oneof or is_list or hasattr(response_model, "from_dict"):

                def data_function():
                    return response_model.from_dict(parsed)

            else:

                def data_function():
                    return response_model.model_validate(parsed)

            try:
                data_function()
                final_data_function = data_function
            except Exception as e:
                model_name = getattr(response_model, "__name__", str(response_model))
                relaxed = False

                if response_model is not None:
                    relax_model_strictness(response_model)

                    try:
                        data_function()
                        relaxed = True
                    except Exception:
                        relaxed = False

                if relaxed:
                    logging.warning(
                        f"{path} response did not match the declared types of "
                        f"{model_name} ({e}). Parsed it with strict typing removed; "
                        "the values follow the types declared by the model."
                    )
                    final_data_function = data_function
                else:
                    logging.warning(
                        f"Failed to parse the {path} response into {model_name} ({e}). "
                        "Returning the raw payload instead of a model."
                    )

                    def final_data_function():
                        return parsed

            return ApiResponse[T](
                data_function=final_data_function,
                status=response.status_code,
                headers=response.headers,
                rate_limits=parse_rate_limit_headers(response.headers),
            )
        except requests.RequestException as e:
            retries_left = retries - attempt
            attempt += 1

            if should_retry_request(e, method, retries_left):
                time.sleep(backoff * attempt)
            else:
                raise NetworkError(error_message=f"Network error: {str(e)}") from e

    raise Exception(f"Request failed after {retries} retries.")


def parse_rate_limit_headers(headers: Dict[str, str]) -> List[RateLimit]:
    """Parses rate limit headers from the response headers.

    :param headers: The response headers.
    :return: A list of RateLimit objects.
    """
    rate_limits: List[RateLimit] = []

    def parse_interval_details(key: str) -> Optional[Dict[str, Union[str, int]]]:
        """Parses interval details from a header key.

        :param key: The header key to parse.
        :return: A dictionary with interval and intervalNum, or None if not matched.
        """
        match = re.match(
            r"x-mbx-used-weight-(\d+)([smhd])|x-mbx-order-count-(\d+)([smhd])",
            key,
            re.IGNORECASE,
        )
        if not match:
            return None

        interval_num = int(match.group(1) or match.group(3))
        interval_letter = (match.group(2) or match.group(4)).upper()

        interval_map = {
            "S": "SECOND",
            "M": "MINUTE",
            "H": "HOUR",
            "D": "DAY",
        }
        interval = interval_map.get(interval_letter)

        if not interval:
            return None

        return {"interval": interval, "intervalNum": interval_num}

    for key, value in headers.items():
        normalized_key = key.lower()
        if value is None:
            continue

        if normalized_key.startswith("x-mbx-used-weight-"):
            details = parse_interval_details(normalized_key)
            if details:
                rate_limits.append(
                    RateLimit(
                        rateLimitType="REQUEST_WEIGHT",
                        interval=details["interval"],
                        intervalNum=details["intervalNum"],
                        count=int(value),
                        retryAfter=None,
                    )
                )
        elif normalized_key.startswith("x-mbx-order-count-"):
            details = parse_interval_details(normalized_key)
            if details:
                rate_limits.append(
                    RateLimit(
                        rateLimitType="ORDERS",
                        interval=details["interval"],
                        intervalNum=details["intervalNum"],
                        count=int(value),
                        retryAfter=None,
                    )
                )

    retry_after_seconds = parse_retry_after(headers)
    if retry_after_seconds is not None:
        for limit in rate_limits:
            limit.retryAfter = retry_after_seconds

    return rate_limits


def parse_retry_after(headers: Dict[str, str]) -> Optional[int]:
    """Read the `Retry-After` response header as a number of seconds.

    Args:
        headers (Dict[str, str]): The response headers.

    Returns:
        Optional[int]: The number of seconds to wait, or `None` when the header
            is absent or is not expressed in seconds.
    """

    retry_after = headers.get("Retry-After", headers.get("retry-after"))

    try:
        return int(retry_after)
    except (TypeError, ValueError):
        return None


def parse_proxies(
    proxy: Optional[Dict[str, Union[str, int, Dict[str, str]]]],
) -> Optional[Dict[str, str]]:
    """Parses proxy settings and returns a `requests`-compatible format.

    Args:
        proxy (Optional[Dict[str, Union[str, int, Dict[str, str]]]]): Proxy configuration dictionary.

    Returns:
        Optional[Dict[str, str]]: A dictionary with formatted proxy URLs for HTTP and HTTPS.
    """
    if not proxy:
        return None

    protocol = proxy.get("protocol", "https")
    host = proxy.get("host", "")
    port = proxy.get("port", "")

    if "auth" in proxy:
        username = quote(str(proxy["auth"].get("username", "")), safe="")
        password = quote(str(proxy["auth"].get("password", "")), safe="")
        proxy_url = f"{protocol}://{username}:{password}@{host}:{port}"
    else:
        proxy_url = f"{protocol}://{host}:{port}"

    return {"https": proxy_url, "http": proxy_url}


def ws_streams_placeholder(stream: str, params: Optional[dict] = None) -> str:
    """Replaces placeholders in the stream string with values from the params dictionary.

    Args:
        stream (str): The stream string with placeholders.
        params (Optional[dict]): A dictionary containing values to replace the placeholders. Defaults to None.

    Returns:
        str: The stream string with placeholders replaced by actual values.
    """
    return _ws_streams_placeholder(stream, params, lowercase_values=True)


def ws_streams_placeholder_preserve_case(
    stream: str, params: Optional[dict] = None
) -> str:
    """Replaces placeholders in the stream string with values from the params dictionary,
    without changing the case of any value. Same as `ws_streams_placeholder`, except that
    `<symbol>`, `<pair>`, `<underlying>` and `<windowSize>` values are kept as given.

    Args:
        stream (str): The stream string with placeholders.
        params (Optional[dict]): A dictionary containing values to replace the placeholders. Defaults to None.

    Returns:
        str: The stream string with placeholders replaced by actual values.
    """
    return _ws_streams_placeholder(stream, params, lowercase_values=False)


# Streams only deliver data for EVM addresses in lowercase. Other chains
# (Solana, Tron, Sui) use case-sensitive addresses and are kept as given.
_EVM_ADDRESS = re.compile(r"0x[0-9a-fA-F]{40}")


def _ws_streams_placeholder(
    stream: str, params: Optional[dict], lowercase_values: bool
) -> str:
    if params is None:
        params = {}

    params = {
        k: v.value if isinstance(v, Enum) else v
        for k, v in params.items()
        if v is not None
    }

    normalized_variables = {
        re.sub(r"[-_]", "", key.lower()): value for key, value in params.items()
    }

    return re.sub(
        r"(@)?<([^>]+)>",
        lambda m: (
            (
                lambda nf, v=normalized_variables: (
                    (
                        (str(v[nf]).lower() if lowercase_values else str(v[nf]))
                        if nf in ("symbol", "pair", "underlying", "windowsize")
                        else (
                            f"@{v[nf]}"
                            if nf == "updatespeed"
                            else (m.group(1) or "")
                            + (
                                str(v[nf]).lower()
                                if lowercase_values
                                and nf == "contractaddress"
                                and _EVM_ADDRESS.fullmatch(str(v[nf]))
                                else str(v[nf])
                            )
                        )
                    )
                    if nf in v and v[nf] is not None
                    else ""
                )
            )(re.sub(r"[-_]", "", m.group(2).lower()))
        ),
        stream,
    )


def parse_ws_rate_limit_headers(
    headers: List[Dict[str, Union[str, int]]],
) -> List[WebsocketApiRateLimit]:
    """Parses WebSocket API rate limit headers from the response headers.

    Args:
        headers (List[Dict[str, Union[str, int]]]): A list of dictionaries representing the rate limit headers.

    Returns:
        List[WebsocketApiRateLimit]: A list of WebsocketApiRateLimit objects parsed from the headers.
    """
    rate_limits: List[WebsocketApiRateLimit] = []
    for header in headers:
        rate_limits.append(WebsocketApiRateLimit(**header))
    return rate_limits


def normalize_query_values(parsed, expected_types=None):
    """Normalizes the values in a parsed query dictionary.

    Args:
        parsed (dict): The parsed query dictionary with string values.
        expected_types (dict, optional): A dictionary specifying the expected types for each key.

    Returns:
        dict: A new dictionary with normalized values.
    """

    def convert(val, expected_type=None):
        val_stripped = val.strip()
        if expected_type:
            if expected_type is bool:
                return val_stripped.lower() == "true"
            elif expected_type is int:
                return int(val_stripped)
            elif expected_type is float:
                return float(val_stripped)
            elif expected_type is str:
                return val_stripped
        val_lower = val_stripped.lower()
        if val_lower == "true":
            return True
        elif val_lower == "false":
            return False
        try:
            return int(val_stripped)
        except ValueError:
            try:
                return float(val_stripped)
            except ValueError:
                return val_stripped

    normalized = {}
    for k, vs in parsed.items():
        ref = expected_types.get(k) if expected_types else None
        converted = [convert(v, type(ref)) for v in vs]
        normalized[k] = converted[0] if len(converted) == 1 else converted

    return normalized


def ws_api_payload(config, payload: Dict, websocket_options: WebsocketApiOptions):
    """Generate payload for websocket API

    Args:
        config: The API configuration.
        payload (Dict): The payload to send.
        websocket_options (WebsocketApiOptions): The WebSocket API options.

    Returns:
        Dict: The generated payload for the WebSocket API.
    """

    payload = copy.copy(payload)

    if websocket_options.api_key and websocket_options.skip_auth is False:
        payload["params"]["apiKey"] = config.api_key

    payload["id"] = payload["params"].pop("id", get_uuid())

    payload["params"] = {
        snake_to_camel(k): (
            json.dumps(make_serializable(v), separators=(",", ":"))
            if isinstance(v, (list, dict))
            else make_serializable(v)
        )
        for k, v in payload["params"].items()
    }

    if websocket_options.is_signed:
        if websocket_options.skip_auth is True:
            if "timestamp" not in payload["params"]:
                payload["params"]["timestamp"] = get_timestamp()
        else:
            payload["params"] = websocket_api_signature(
                config, payload["params"], websocket_options.signer
            )

    return payload


def websocket_api_signature(
    config, payload: Optional[Dict] = None, signer: Optional[Signers] = None
) -> dict:
    """Generate signature for websocket API

    Args:
        payload (Optional[Dict]): Payload.
        signer (Optional[Signers]): Signer for the payload.
    Returns:
        dict: The generated signature for the WebSocket API.
    """

    if payload is None:
        payload = {}
    payload["apiKey"] = config.api_key
    if "timestamp" not in payload:
        payload["timestamp"] = get_timestamp()
    parameters = OrderedDict(sorted(payload.items()))
    parameters["signature"] = get_signature(config, urlencode(parameters), signer)
    return parameters


def get_validator_field_map(response_model_cls: Type[BaseModel]) -> dict[str, str]:
    """Map User Data response schema class name to oneof_schema_N_validator field dynamically

    Args:
        response_model_cls (Type[BaseModel]): The response model class.

    Returns:
        dict[str, str]: The mapping of field names to validator field names.
    """

    field_map = {}
    annotations = getattr(response_model_cls, "__annotations__", {})

    for field_name, annotation in annotations.items():
        if field_name.startswith("oneof_schema_") and field_name.endswith("_validator"):
            if getattr(annotation, "__origin__", None) is Union:
                type_ = next(
                    (arg for arg in get_args(annotation) if arg is not type(None)), None
                )
            else:
                type_ = annotation
            if isinstance(type_, str):
                type_ = re.sub(r"^Optional\[(.*)\]$", r"\1", type_)

            if type_:
                field_map[type_] = field_name

    return field_map


def normalize_event_name(name: str) -> str:
    """Normalize an event name or schema class name for comparison.

    Args:
        name (str): The event name or schema class name.

    Returns:
        str: The normalized name.
    """

    return name.replace("_", "").replace("-", "").lower()


def resolve_model_from_event(
    response_model_cls: Type[BaseModel], event_name: str
) -> Type[BaseModel]:
    """Resolve the correct model class for the websocket event dynamically.

    Args:
        response_model_cls (Type[BaseModel]): The response model class.
        event_name (str): The name of the event.

    Returns:
        Type[BaseModel]: The resolved model class or None.
    """

    if not event_name:
        return None

    one_of_schemas_field = response_model_cls.__pydantic_fields__.get("one_of_schemas")
    if not one_of_schemas_field:
        return None

    one_of_schemas = list(one_of_schemas_field.default)
    event_to_class_map = {normalize_event_name(name): name for name in one_of_schemas}

    class_name = event_to_class_map.get(normalize_event_name(event_name))
    if not class_name:
        return None

    module = importlib.import_module(response_model_cls.__module__)
    return getattr(module, class_name, None)


def parse_user_event(payload: dict, response_model_cls: Type[BaseModel]) -> BaseModel:
    """Parse user event to response model.

    Args:
        payload (dict): The payload dictionary containing event data.
        response_model_cls (Type[BaseModel]): The response model class.

    Returns:
        BaseModel: The parsed response model instance.
    """

    event_name = payload.get("e")
    model_cls = resolve_model_from_event(response_model_cls, event_name)

    if not model_cls:
        logging.warning(
            f"Unknown user data event `{event_name}`, returning raw payload"
        )
        return _wrap_raw_payload(payload, response_model_cls)

    try:
        instance = (
            model_cls.from_dict(payload)
            if hasattr(model_cls, "from_dict")
            else model_cls.model_validate(payload)
        )
        validator_field_map = get_validator_field_map(response_model_cls)
        kwargs = {"actual_instance": instance}
        if validator_field := validator_field_map.get(model_cls.__name__):
            kwargs[validator_field] = instance
        return response_model_cls(**kwargs)

    except Exception as e:
        logging.warning(f"Failed to parse {event_name}: {e}")
        return _wrap_raw_payload(payload, response_model_cls)


def _wrap_raw_payload(payload: dict, response_model_cls: Type[BaseModel]) -> BaseModel:
    """Wrap an unparsed payload in the response model without validating it.

    Args:
        payload (dict): The raw payload dictionary.
        response_model_cls (Type[BaseModel]): The response model class.

    Returns:
        BaseModel: The response model instance holding the raw payload.
    """

    return response_model_cls.model_construct(actual_instance=payload)


def redact_sensitive_info(config: dict) -> dict:
    """Redacts sensitive information from the configuration for logging purposes.

    Args:
        config (Union[ConfigurationWebSocketAPI, ConfigurationRestAPI]): The configuration object to redact.
    Returns:
        dict: A dictionary representation of the configuration with sensitive information redacted.
    """
    redacted_config = copy.deepcopy(config)
    SENSITIVE_KEYS = ["apiKey", "signature"]

    if isinstance(redacted_config, dict) or isinstance(redacted_config, OrderedDict):
        for key, value in redacted_config.items():
            if key in SENSITIVE_KEYS:
                redacted_config[key] = "[REDACTED]"
            else:
                if isinstance(value, (dict, OrderedDict, list)):
                    redacted_config[key] = redact_sensitive_info(value)
    elif isinstance(redacted_config, list):
        for i, item in enumerate(redacted_config):
            if isinstance(item, (dict, OrderedDict, list)):
                redacted_config[i] = redact_sensitive_info(item)

    return redacted_config


class _ConfigurationAttributes:
    """Holds the attributes of a configuration.

    It exists only so that `RedactedRepr` can shadow `__dict__` with a redacted view: the
    accessor this class owns still reaches the attributes as they are really stored.
    """


_instance_attributes = _ConfigurationAttributes.__dict__["__dict__"]


def _real_attributes(configuration: Any) -> dict:
    """Returns the attributes of a configuration as they are stored, unredacted.

    Args:
        configuration (Any): A REST or WebSocket configuration object, or a plain dict.

    Returns:
        dict: The attributes, read past the redacted `__dict__` of `RedactedRepr`.
    """

    if isinstance(configuration, _ConfigurationAttributes):
        return _instance_attributes.__get__(configuration)

    return vars(configuration) if hasattr(configuration, "__dict__") else configuration


def redact_configuration(configuration: Any) -> dict:
    """Builds a loggable view of a configuration, with its credentials redacted.

    Args:
        configuration (Any): A REST or WebSocket configuration object.

    Returns:
        dict: The configuration fields, with every credential replaced by
            `[REDACTED]`. A credential left unset stays `None`, so an absent
            secret is still told apart from a redacted one.
    """

    SENSITIVE_FIELDS = [
        "api_key",
        "api_secret",
        "private_key",
        "private_key_passphrase",
        "ws_token",
    ]
    SENSITIVE_HEADERS = ["x-mbx-apikey", "x-oc-apikey"]

    fields = _real_attributes(configuration)

    redacted_config = {}

    for key, value in fields.items():
        if value is None:
            redacted_config[key] = None
        elif key in SENSITIVE_FIELDS:
            redacted_config[key] = "[REDACTED]"
        elif key == "base_headers" and isinstance(value, dict):
            redacted_config[key] = {
                header: (
                    "[REDACTED]"
                    if header.lower() in SENSITIVE_HEADERS and header_value
                    else header_value
                )
                for header, header_value in value.items()
            }
        elif key == "proxy" and isinstance(value, dict):
            auth = value.get("auth")
            redacted_config[key] = (
                {**value, "auth": {**auth, "password": "[REDACTED]"}}
                if isinstance(auth, dict) and auth.get("password")
                else value
            )
        else:
            redacted_config[key] = value

    return redacted_config


class RedactedRepr(_ConfigurationAttributes):
    """Renders a configuration with its credentials redacted."""

    @property
    def __dict__(self) -> dict:
        return redact_configuration(self)

    def __getstate__(self) -> dict:
        return dict(_instance_attributes.__get__(self))

    def __setstate__(self, state: dict) -> None:
        _instance_attributes.__get__(self).update(state)

    def __repr__(self) -> str:
        fields = ", ".join(
            f"{name}={value!r}" for name, value in redact_configuration(self).items()
        )
        return f"{type(self).__name__}({fields})"


def resolve_https_agent(https_agent: Any) -> Any:
    """Resolves a configured `https_agent` into the `ssl` argument for `aiohttp`.

    Args:
        https_agent (Any): The `https_agent` set on the configuration.

    Returns:
        Any: The value to pass as the `ssl` argument of `ws_connect`.

    Warns:
        UserWarning: If `https_agent` is `False`, which disables TLS certificate
            verification.
    """

    if https_agent is False:
        warnings.warn(
            "https_agent=False disables TLS certificate verification for this "
            "WebSocket connection, which leaves it open to man-in-the-middle "
            "attacks. Pass an `ssl.SSLContext`, or leave `https_agent` unset to "
            "use the default verified context.",
            UserWarning,
            stacklevel=2,
        )
        return False

    return True if https_agent is None else https_agent
