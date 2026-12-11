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
from decimal import Context, Decimal, localcontext
import pickle
import re
import ssl
import time
import unittest
import warnings
import hmac
import hashlib
import json
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    StrictFloat,
    StrictInt,
    StrictStr,
    ValidationError,
)
import requests
from urllib3.exceptions import NewConnectionError

from base64 import b64decode, b64encode
from collections import OrderedDict
from Crypto.Hash import SHA256
from Crypto.PublicKey import RSA, ECC
from Crypto.Signature import pkcs1_15, eddsa
from datetime import datetime
from enum import Enum
from types import SimpleNamespace
from typing import Annotated, Any, ClassVar, Dict, List, Optional, Set, Union
from unittest.mock import Mock, patch
from urllib.parse import urlencode

from binance_common.constants import TimeUnit
from binance_common.configuration import (
    ConfigurationRestAPI,
    ConfigurationWebSocketAPI,
    ConfigurationWebSocketStreams,
)
from binance_common.errors import (
    BadRequestError,
    UnauthorizedError,
    ForbiddenError,
    NotFoundError,
    RateLimitBanError,
    TooManyRequestsError,
    ServerError,
    NetworkError,
)
from binance_common.models import RateLimit, WebsocketApiOptions
from binance_common.utils import (
    clean_none_value,
    encoded_string,
    get_iso_8601,
    get_signature,
    get_timestamp,
    get_uuid,
    get_validator_field_map,
    hmac_hashing,
    is_one_of_model,
    make_serializable,
    mount_https_agent,
    normalize_event_name,
    normalize_query_values,
    parse_proxies,
    parse_user_event,
    parse_rate_limit_headers,
    parse_ws_rate_limit_headers,
    redact_configuration,
    redact_sensitive_info,
    relax_model_strictness,
    resolve_https_agent,
    resolve_model_from_event,
    send_request,
    strip_strict_types,
    should_retry_request,
    transform_query,
    validate_time_unit,
    web3_signature,
    websocket_api_signature,
    ws_api_payload,
    ws_streams_placeholder,
    ws_streams_placeholder_preserve_case,
)
from binance_common.headers import sanitize_header_value, parse_custom_headers
from binance_common.signature import Signers


class TestHmacHashing(unittest.TestCase):
    def test_valid_hmac_hashing(self):
        api_secret = "mysecretkey"
        payload = "testpayload"
        expected_hash = hmac.new(
            api_secret.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256
        ).hexdigest()
        self.assertEqual(hmac_hashing(api_secret, payload), expected_hash)

    def test_empty_payload(self):
        api_secret = "mysecretkey"
        payload = ""
        expected_hash = hmac.new(
            api_secret.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256
        ).hexdigest()
        self.assertEqual(hmac_hashing(api_secret, payload), expected_hash)

    def test_empty_api_secret(self):
        api_secret = ""
        payload = "testpayload"
        expected_hash = hmac.new(
            api_secret.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256
        ).hexdigest()
        self.assertEqual(hmac_hashing(api_secret, payload), expected_hash)

    def test_both_empty(self):
        api_secret = ""
        payload = ""
        expected_hash = hmac.new(
            api_secret.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256
        ).hexdigest()
        self.assertEqual(hmac_hashing(api_secret, payload), expected_hash)

    def test_different_inputs(self):
        api_secret_1 = "key1"
        api_secret_2 = "key2"
        payload_1 = "data1"
        payload_2 = "data2"
        self.assertNotEqual(
            hmac_hashing(api_secret_1, payload_1), hmac_hashing(api_secret_2, payload_2)
        )
        self.assertNotEqual(
            hmac_hashing(api_secret_1, payload_1), hmac_hashing(api_secret_1, payload_2)
        )
        self.assertNotEqual(
            hmac_hashing(api_secret_1, payload_1), hmac_hashing(api_secret_2, payload_1)
        )


class TestRsaSignature(unittest.TestCase):
    def test_valid_rsa_signature(self):
        private_key = RSA.generate(2048)
        private_pem = private_key.export_key().decode("utf-8")
        payload = "testpayload"

        config = Mock(private_key=private_pem, api_secret=None)
        signer = Signers.get_signer(private_pem)

        signature = get_signature(config, payload, signer=signer)

        public_key = private_key.publickey()
        digest = SHA256.new(payload.encode("utf-8"))
        decoded_signature = b64decode(signature)

        try:
            pkcs1_15.new(public_key).verify(digest, decoded_signature)
            verified = True
        except (ValueError, TypeError):
            verified = False

        self.assertTrue(verified)

    def test_invalid_rsa_signature(self):
        private_key = RSA.generate(2048)
        another_private_key = RSA.generate(2048)
        private_pem = private_key.export_key().decode("utf-8")
        payload = "testpayload"

        config = Mock(private_key=private_pem, api_secret=None)
        signer = Signers.get_signer(private_pem)

        signature = get_signature(config, payload, signer=signer)

        wrong_public_key = another_private_key.publickey()
        digest = SHA256.new(payload.encode("utf-8"))
        decoded_signature = b64decode(signature)

        with self.assertRaises(ValueError):
            pkcs1_15.new(wrong_public_key).verify(digest, decoded_signature)


class TestEd25519Signature(unittest.TestCase):
    def test_valid_ed25519_signature(self):
        private_key = ECC.generate(curve="ed25519")
        private_pem = private_key.export_key(format="PEM")
        payload = "testpayload"

        config = Mock(private_key=private_pem, api_secret=None)
        signer = Signers.get_signer(private_pem)

        signature = get_signature(config, payload, signer)

        public_key = private_key.public_key()
        decoded_signature = b64decode(signature)
        verifier = eddsa.new(public_key, "rfc8032")

        try:
            verifier.verify(payload.encode("utf-8"), decoded_signature)
            verified = True
        except ValueError:
            verified = False

        self.assertTrue(verified)

    def test_invalid_ed25519_signature(self):
        private_key = ECC.generate(curve="ed25519")
        another_private_key = ECC.generate(curve="ed25519")
        private_pem = private_key.export_key(format="PEM")
        payload = "testpayload"

        config = Mock(private_key=private_pem, api_secret=None)
        signer = Signers.get_signer(private_pem)

        signature = get_signature(config, payload, signer)

        public_key = another_private_key.public_key()
        decoded_signature = b64decode(signature)
        verifier = eddsa.new(public_key, "rfc8032")

        with self.assertRaises(ValueError):
            verifier.verify(payload.encode("utf-8"), decoded_signature)


class TestClearRsaCache(unittest.TestCase):
    def setUp(self):
        Signers.clear_rsa_cache()

    def tearDown(self):
        Signers.clear_rsa_cache()

    def test_clear_rsa_cache_removes_keys_and_signers(self):
        private_key = RSA.generate(2048)
        private_pem = private_key.export_key().decode("utf-8")

        Signers.get_rsa_signer(private_pem, None)

        self.assertGreater(len(Signers._rsa_keys), 0)
        self.assertGreater(len(Signers._rsa_signers), 0)

        Signers.clear_rsa_cache()

        self.assertEqual(len(Signers._rsa_keys), 0)
        self.assertEqual(len(Signers._rsa_signers), 0)

    def test_clear_rsa_cache_when_already_empty(self):
        self.assertEqual(len(Signers._rsa_keys), 0)
        self.assertEqual(len(Signers._rsa_signers), 0)

        try:
            Signers.clear_rsa_cache()
            cleared = True
        except Exception:
            cleared = False

        self.assertTrue(cleared)
        self.assertEqual(len(Signers._rsa_keys), 0)
        self.assertEqual(len(Signers._rsa_signers), 0)

    def test_clear_rsa_cache_does_not_affect_ed25519_cache(self):
        rsa_private_key = RSA.generate(2048)
        rsa_private_pem = rsa_private_key.export_key().decode("utf-8")
        Signers.get_rsa_signer(rsa_private_pem, None)

        ed25519_private_key = ECC.generate(curve="ed25519")
        ed25519_private_pem = ed25519_private_key.export_key(format="PEM")
        Signers.get_ed25519_signer(ed25519_private_pem, None)

        ed25519_keys_before = len(Signers._ed25519_keys)
        ed25519_signers_before = len(Signers._ed25519_signers)

        Signers.clear_rsa_cache()

        self.assertEqual(len(Signers._rsa_keys), 0)
        self.assertEqual(len(Signers._rsa_signers), 0)
        self.assertEqual(len(Signers._ed25519_keys), ed25519_keys_before)
        self.assertEqual(len(Signers._ed25519_signers), ed25519_signers_before)

        Signers.clear_ed25519_cache()

    def test_clear_rsa_cache_forces_key_reimport(self):
        private_key = RSA.generate(2048)
        private_pem = private_key.export_key().decode("utf-8")

        signer_before = Signers.get_rsa_signer(private_pem, None)

        Signers.clear_rsa_cache()

        signer_after = Signers.get_rsa_signer(private_pem, None)

        self.assertIsNot(signer_before, signer_after)


class TestClearEd25519Cache(unittest.TestCase):
    def setUp(self):
        Signers.clear_ed25519_cache()

    def tearDown(self):
        Signers.clear_ed25519_cache()

    def test_clear_ed25519_cache_removes_keys_and_signers(self):
        private_key = ECC.generate(curve="ed25519")
        private_pem = private_key.export_key(format="PEM")

        Signers.get_ed25519_signer(private_pem, None)

        self.assertGreater(len(Signers._ed25519_keys), 0)
        self.assertGreater(len(Signers._ed25519_signers), 0)

        Signers.clear_ed25519_cache()

        self.assertEqual(len(Signers._ed25519_keys), 0)
        self.assertEqual(len(Signers._ed25519_signers), 0)

    def test_clear_ed25519_cache_when_already_empty(self):
        self.assertEqual(len(Signers._ed25519_keys), 0)
        self.assertEqual(len(Signers._ed25519_signers), 0)

        try:
            Signers.clear_ed25519_cache()
            cleared = True
        except Exception:
            cleared = False

        self.assertTrue(cleared)
        self.assertEqual(len(Signers._ed25519_keys), 0)
        self.assertEqual(len(Signers._ed25519_signers), 0)

    def test_clear_ed25519_cache_does_not_affect_rsa_cache(self):
        rsa_private_key = RSA.generate(2048)
        rsa_private_pem = rsa_private_key.export_key().decode("utf-8")
        Signers.get_rsa_signer(rsa_private_pem, None)

        ed25519_private_key = ECC.generate(curve="ed25519")
        ed25519_private_pem = ed25519_private_key.export_key(format="PEM")
        Signers.get_ed25519_signer(ed25519_private_pem, None)

        rsa_keys_before = len(Signers._rsa_keys)
        rsa_signers_before = len(Signers._rsa_signers)

        Signers.clear_ed25519_cache()

        self.assertEqual(len(Signers._ed25519_keys), 0)
        self.assertEqual(len(Signers._ed25519_signers), 0)
        self.assertEqual(len(Signers._rsa_keys), rsa_keys_before)
        self.assertEqual(len(Signers._rsa_signers), rsa_signers_before)

        Signers.clear_rsa_cache()

    def test_clear_ed25519_cache_forces_key_reimport(self):
        private_key = ECC.generate(curve="ed25519")
        private_pem = private_key.export_key(format="PEM")

        signer_before = Signers.get_ed25519_signer(private_pem, None)

        Signers.clear_ed25519_cache()

        signer_after = Signers.get_ed25519_signer(private_pem, None)

        self.assertIsNot(signer_before, signer_after)


class TestCleanNoneValue(unittest.TestCase):
    def test_remove_none_values(self):
        input_dict = {"a": 1, "b": None, "c": 3, "d": None}
        expected_output = {"a": 1, "c": 3}
        self.assertEqual(clean_none_value(input_dict), expected_output)

    def test_all_none_values(self):
        input_dict = {"a": None, "b": None, "c": None}
        expected_output = {}
        self.assertEqual(clean_none_value(input_dict), expected_output)

    def test_no_none_values(self):
        input_dict = {"a": 1, "b": 2, "c": 3}
        expected_output = {"a": 1, "b": 2, "c": 3}
        self.assertEqual(clean_none_value(input_dict), expected_output)

    def test_empty_dictionary(self):
        input_dict = {}
        expected_output = {}
        self.assertEqual(clean_none_value(input_dict), expected_output)

    def test_mixed_types(self):
        input_dict = {"a": 0, "b": False, "c": None, "d": "", "e": [], "f": {}}
        expected_output = {"a": 0, "b": False, "d": ""}
        self.assertEqual(clean_none_value(input_dict), expected_output)

    def test_clean_none_value_with_class(self):
        class Dummy:
            def __init__(self):
                self.a = 0
                self.b = False
                self.c = ""
                self.d = None
                self.e = []
                self.f = {}

        obj = Dummy()
        cleaned = clean_none_value(obj)

        expected = {"a": 0, "b": False, "c": ""}

        assert cleaned == expected

    def test_clean_none_value_with_array_of_dicts(self):
        input_list = [
            {"a": 0, "b": False, "c": None, "d": "", "e": [], "f": {}},
        ]
        expected_output = [{"a": 0, "b": False, "d": ""}]

        assert clean_none_value(input_list) == expected_output

    def test_clean_none_value_with_enum(self):
        class BasisPeriodEnum(Enum):
            TEST_A = "TEST_A"
            TEST_B = "TEST_B"

        input_list = [
            {
                "a": 0,
                "b": False,
                "c": BasisPeriodEnum.TEST_A,
                "d": "",
                "e": [],
                "f": {},
            },
        ]
        expected_output = [{"a": 0, "b": False, "c": "TEST_A", "d": ""}]

        assert clean_none_value(input_list) == expected_output


class TestGetTimestamp(unittest.TestCase):
    def test_timestamp_is_integer(self):
        timestamp = get_timestamp()
        self.assertIsInstance(timestamp, int)

    def test_timestamp_is_current(self):
        lower_bound = int(time.time() * 1000)
        timestamp = get_timestamp()
        upper_bound = int(time.time() * 1000)

        self.assertGreaterEqual(timestamp, lower_bound)
        self.assertLessEqual(timestamp, upper_bound)

    def test_timestamps_are_increasing(self):
        timestamp1 = get_timestamp()
        time.sleep(0.01)
        timestamp2 = get_timestamp()

        self.assertGreater(timestamp2, timestamp1)


class TestGetIso8601(unittest.TestCase):
    def test_get_iso_8601_returns_string(self):
        timestamp = get_iso_8601()
        self.assertIsInstance(timestamp, str)

    def test_get_iso_8601_format(self):
        timestamp = get_iso_8601()
        self.assertRegex(timestamp, r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$")

    def test_get_iso_8601_parseable(self):
        timestamp = get_iso_8601()
        parsed = datetime.strptime(timestamp, "%Y-%m-%dT%H:%M:%S.%fZ")
        self.assertIsInstance(parsed, datetime)


class Dummy:
    def __init__(self, a, b):
        self.a = a
        self.b = b


class TestMakeSerializable(unittest.TestCase):

    def test_list_of_objects(self):
        obj1 = Dummy(1, 2)
        obj2 = Dummy(3, 4)
        result = make_serializable([obj1, obj2])
        self.assertEqual(result, [obj1.__dict__, obj2.__dict__])

    def test_boolean(self):
        self.assertEqual(make_serializable(True), "true")
        self.assertEqual(make_serializable(False), "false")

    def test_float(self):
        self.assertEqual(make_serializable(3.14), "3.14")
        self.assertEqual(make_serializable(-2.5), "-2.5")
        self.assertEqual(make_serializable(0.1 + 0.2), "0.30000000000000004")

    def test_enum(self):
        class Color(Enum):
            RED = "red"
            BLUE = "blue"

        self.assertEqual(make_serializable(Color.RED), "red")
        self.assertEqual(make_serializable(Color.BLUE), "blue")

    def test_object_with_dict(self):
        obj = Dummy(5, 6)
        result = make_serializable(obj)
        self.assertEqual(result, obj.__dict__)

    def test_int(self):
        self.assertEqual(make_serializable(42), "42")
        self.assertEqual(make_serializable(-1), "-1")

    def test_decimal(self):
        self.assertEqual(make_serializable(Decimal("0.001")), "0.001")
        self.assertEqual(make_serializable(Decimal("3.14")), "3.14")
        self.assertEqual(make_serializable(Decimal("0.00000001")), "0.00000001")
        self.assertEqual(make_serializable(Decimal("1E-8")), "0.00000001")
        self.assertEqual(make_serializable(Decimal("1E+8")), "100000000")
        self.assertEqual(make_serializable(Decimal("1.2300")), "1.2300")
        self.assertEqual(make_serializable(Decimal("0")), "0")
        self.assertEqual(make_serializable(Decimal("0.0")), "0.0")
        self.assertEqual(make_serializable(Decimal("-0")), "-0")
        self.assertEqual(make_serializable(Decimal("-0.0")), "-0.0")
        self.assertEqual(make_serializable(Decimal("-1.50")), "-1.50")
        self.assertEqual(make_serializable(Decimal("Infinity")), "Infinity")
        self.assertEqual(make_serializable(Decimal("-Infinity")), "-Infinity")
        self.assertEqual(make_serializable(Decimal("NaN")), "NaN")
        self.assertEqual(make_serializable(Decimal("sNaN")), "sNaN")

        long_value = Decimal("1.23456789012345678901234567890123456789")
        with localcontext(Context(prec=6)):
            self.assertEqual(
                make_serializable(long_value),
                "1.23456789012345678901234567890123456789",
            )

    def test_string(self):
        self.assertEqual(make_serializable("hello"), "hello")

    def test_list_of_mixed(self):
        obj = Dummy(1, 2)
        lst = [obj, 10, "test", True]
        result = make_serializable(lst)
        expected = [obj.__dict__, 10, "test", True]
        self.assertEqual(result, expected)


class TestTransformQuery(unittest.TestCase):

    def test_transform_dict(self):
        data = {"first_name": "John", "last_name": "Doe", "age": 30}
        expected = {"firstName": "John", "lastName": "Doe", "age": 30}
        self.assertEqual(transform_query(data), expected)

    def test_transform_nested_dict(self):
        data = {
            "user_info": {"first_name": "Alice", "last_name": "Smith"},
            "is_active": True,
        }
        expected = {
            "userInfo": {"firstName": "Alice", "lastName": "Smith"},
            "isActive": "true",
        }
        self.assertEqual(transform_query(data), expected)

    def test_transform_list_of_dicts(self):
        data = [{"first_name": "John"}, {"first_name": "Jane"}]
        expected = [{"firstName": "John"}, {"firstName": "Jane"}]
        self.assertEqual(transform_query(data), expected)

    def test_transform_mixed_list(self):
        data = [1, "two", {"three_four": 4}]
        expected = [1, "two", {"threeFour": 4}]
        self.assertEqual(transform_query(data), expected)

    def test_transform_primitive_types(self):
        self.assertEqual(transform_query(42), 42)
        self.assertEqual(transform_query(3.14), "3.14")
        self.assertEqual(transform_query(True), "true")
        self.assertEqual(transform_query("hello"), "hello")

    def test_empty_structures(self):
        self.assertEqual(transform_query({}), {})
        self.assertEqual(transform_query([]), [])


class TestEncodedString(unittest.TestCase):
    def test_encode_regular_string(self):
        query = {"message": "hello world"}
        expected_output = urlencode(query, doseq=True)
        self.assertEqual(encoded_string(query), expected_output)

    def test_encode_string_with_special_characters(self):
        query = {"email": "test@example.com"}
        expected_output = urlencode(query, doseq=True)
        self.assertEqual(encoded_string(query), expected_output)

    def test_encode_empty_string(self):
        query = {}
        expected_output = urlencode(query, doseq=True)
        self.assertEqual(encoded_string(query), expected_output)

    def test_encode_string_with_multiple_at_symbols(self):
        query = {"user": "test@example.com", "admin": "admin@domain.com"}
        expected_output = urlencode(query, doseq=True)
        self.assertEqual(encoded_string(query), expected_output)

    def test_encode_string_with_array(self):
        query = {"ids": [1, 2, 3]}
        expected_output = "ids=%5B1%2C2%2C3%5D"
        self.assertEqual(encoded_string(query), expected_output)

    def test_encode_with_class_instances_in_list(self):
        class Dummy:
            def __init__(self, a, b):
                self.a = a
                self.b = b

        dummy_instance = Dummy("value1", 123)
        query = {"items": [dummy_instance]}

        expected_value = urlencode(
            {"items": json.dumps([{"a": "value1", "b": 123}], separators=(",", ":"))},
            doseq=True,
        )

        self.assertEqual(encoded_string(query), expected_value)

    def test_encode_decimal_financial_params(self):
        query = {
            "price": Decimal("0.00000001"),
            "quantity": Decimal("1.2300"),
            "order_info": {
                "min_price": Decimal("1E-8"),
                "max_qty": Decimal("1E+8"),
                "ids": [1, Decimal("-1.50")],
            },
        }
        expected_value = urlencode(
            {
                "price": "0.00000001",
                "quantity": "1.2300",
                "orderInfo": json.dumps(
                    {
                        "minPrice": "0.00000001",
                        "maxQty": "100000000",
                        "ids": [1, "-1.50"],
                    },
                    separators=(",", ":"),
                ),
            },
            doseq=True,
        )

        result = encoded_string(query)
        self.assertEqual(result, expected_value)
        self.assertNotRegex(result, r"\dE[+-]")

    def test_encode_with_snake_case(self):
        query = {"user_email": "test@example.com", "admin_email": "admin@domain.com"}

        expected_value = urlencode(
            {"userEmail": "test@example.com", "adminEmail": "admin@domain.com"},
            doseq=True,
        )

        self.assertEqual(encoded_string(query), expected_value)


class TestIsOneOfModel(unittest.TestCase):

    class DummyOneOf(BaseModel):
        a: int
        b: str
        actual_instance_must_validate_oneof: ClassVar[bool] = True

        def is_oneof_model() -> bool:
            return True

    class DummyNotOneOf(BaseModel):
        x: float

    def test_is_one_of_model_valid(self):
        self.assertTrue(is_one_of_model(self.DummyOneOf))

    def test_is_one_of_model_invalid(self):
        self.assertFalse(is_one_of_model(self.DummyNotOneOf))


class TestGetUUID(unittest.TestCase):
    def test_uuid_is_string(self):
        generated_uuid = get_uuid()
        self.assertIsInstance(generated_uuid, str)

    def test_uuid_is_valid_format(self):
        generated_uuid = get_uuid()
        uuid_regex = re.compile(
            r"^[a-f0-9]{8}-[a-f0-9]{4}-[1-5][a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$",
            re.IGNORECASE,
        )
        self.assertRegex(generated_uuid, uuid_regex)

    def test_uuid_is_unique(self):
        uuid1 = get_uuid()
        uuid2 = get_uuid()
        self.assertNotEqual(uuid1, uuid2)


class TestValidateTimeUnit(unittest.TestCase):
    def test_valid_time_units(self):
        valid_units = [
            TimeUnit.MICROSECOND.value,
            TimeUnit.microsecond.value,
            TimeUnit.MILLISECOND.value,
            TimeUnit.millisecond.value,
        ]
        for unit in valid_units:
            with self.subTest(unit=unit):
                self.assertEqual(validate_time_unit(unit), unit)

    def test_invalid_time_unit(self):
        with self.assertRaises(ValueError):
            validate_time_unit("weeks")

        with self.assertRaises(ValueError):
            validate_time_unit("random_unit")

    def test_none_time_unit(self):
        self.assertIsNone(validate_time_unit(None))


class TestGetSignature(unittest.TestCase):
    def setUp(self):
        self.hmac_secret = "mysecret"

        self.hmac_config = Mock(
            api_secret=self.hmac_secret, private_key=None, private_key_algo=None
        )

        self.rsa_key = RSA.generate(2048)
        self.rsa_config = Mock(
            api_secret=None,
            private_key=self.rsa_key.export_key().decode("utf-8"),
            private_key_passphrase=None,
        )

        self.ed25519_key = ECC.generate(curve="ed25519")
        self.ed25519_config = Mock(
            api_secret=None,
            private_key=self.ed25519_key.export_key(format="PEM"),
            private_key_passphrase=None,
        )

        self.invalid_algo_config = Mock(
            api_secret=None,
            private_key="some_private_key",
            private_key_passphrase=None,
        )

        self.missing_keys_config = Mock(api_secret=None, private_key=None)

    def test_hmac_signature(self):
        payload = {"key": "value"}
        payload_str = json.dumps(payload, separators=(",", ":"))
        expected_signature = hmac_hashing(self.hmac_secret, payload_str)
        self.assertEqual(
            get_signature(self.hmac_config, payload_str), expected_signature
        )

    def test_rsa_signature(self):
        payload = {"key": "value"}
        payload_str = json.dumps(payload, separators=(",", ":"))
        signer = Signers.get_signer(self.rsa_key.export_key().decode("utf-8"))
        expected_signature = b64encode(
            signer.sign(SHA256.new(payload_str.encode("utf-8")))
        ).decode("utf-8")
        self.assertEqual(
            get_signature(self.rsa_config, payload_str, signer), expected_signature
        )

    def test_ed25519_signature(self):
        payload = {"key": "value"}
        payload_str = json.dumps(payload, separators=(",", ":"))
        signer = Signers.get_signer(self.ed25519_key.export_key(format="PEM"))
        expected_signature = b64encode(signer.sign(payload_str.encode("utf-8"))).decode(
            "utf-8"
        )
        self.assertEqual(
            get_signature(self.ed25519_config, payload_str, signer), expected_signature
        )

    def test_invalid_private_key_algo(self):
        with self.assertRaises(ValueError) as context:
            Signers.get_signer(self.invalid_algo_config.private_key)
        self.assertEqual(
            str(context.exception),
            "Unsupported or invalid private key format. Private key must be either 'RSA' or 'ED25519'",
        )

    def test_missing_keys(self):
        payload = {"key": "value"}
        payload_str = json.dumps(payload, separators=(",", ":"))
        with self.assertRaises(ValueError) as context:
            get_signature(self.missing_keys_config, payload_str)
        self.assertEqual(
            str(context.exception),
            "Either 'api_secret' or 'private_key' must be provided for signed requests.",
        )


class TestWeb3Signature(unittest.TestCase):
    @patch("binance_common.utils.clean_none_value", side_effect=lambda x: x)
    def test_web3_signature_with_api_secret(self, mock_clean_none):
        config = ConfigurationRestAPI(
            api_key="test_key",
            api_secret="test_secret",
            base_path="https://api.test.com",
            retries=3,
            backoff=1,
            timeout=5000,
            proxy=None,
            compression=False,
            https_agent=None,
            keep_alive=False,
        )

        timestamp = "2026-06-03T10:20:30.123Z"
        result = web3_signature(
            config=config,
            method="post",
            path="/test/path",
            encoded_payload="a=1&b=2",
            timestamp=timestamp,
            body={"foo": "bar"},
        )

        expected_pre_hash = (
            '2026-06-03T10:20:30.123ZPOST/build/test/path?a=1&b=2{"foo":"bar"}'
        )
        expected_signature = b64encode(
            hmac.new(
                config.api_secret.encode("utf-8"),
                expected_pre_hash.encode("utf-8"),
                hashlib.sha256,
            ).digest()
        ).decode("utf-8")

        self.assertEqual(result, expected_signature)

    @patch("binance_common.utils.get_signature", return_value="external_signature")
    @patch("binance_common.utils.clean_none_value", side_effect=lambda x: x)
    def test_web3_signature_without_api_secret_uses_get_signature(
        self,
        mock_clean_none,
        mock_get_signature,
    ):
        config = ConfigurationRestAPI(
            api_key="test_key",
            api_secret=None,
            base_path="https://api.test.com",
            retries=3,
            backoff=1,
            timeout=5000,
            proxy=None,
            compression=False,
            https_agent=None,
            keep_alive=False,
        )

        timestamp = "2026-06-03T10:20:30.123Z"
        signer = Mock()

        result = web3_signature(
            config=config,
            method="GET",
            path="/test/path",
            encoded_payload="a=1",
            timestamp=timestamp,
            body={"foo": "bar"},
            signer=signer,
        )

        expected_pre_hash = (
            '2026-06-03T10:20:30.123ZGET/build/test/path?a=1{"foo":"bar"}'
        )

        self.assertEqual(result, "external_signature")
        mock_get_signature.assert_called_once_with(config, expected_pre_hash, signer)

    @patch("binance_common.utils.clean_none_value", side_effect=lambda x: x)
    def test_web3_signature_without_body(self, mock_clean_none):
        config = ConfigurationRestAPI(
            api_key="test_key",
            api_secret="test_secret",
            base_path="https://api.test.com",
            retries=3,
            backoff=1,
            timeout=5000,
            proxy=None,
            compression=False,
            https_agent=None,
            keep_alive=False,
        )

        timestamp = "2026-06-03T10:20:30.123Z"
        result = web3_signature(
            config=config,
            method="GET",
            path="/test/path",
            encoded_payload="a=1",
            timestamp=timestamp,
            body=None,
        )

        expected_pre_hash = "2026-06-03T10:20:30.123ZGET/build/test/path?a=1"
        expected_signature = b64encode(
            hmac.new(
                config.api_secret.encode("utf-8"),
                expected_pre_hash.encode("utf-8"),
                hashlib.sha256,
            ).digest()
        ).decode("utf-8")

        self.assertEqual(result, expected_signature)

    @patch("binance_common.utils.clean_none_value", side_effect=lambda x: x)
    def test_web3_signature_without_encoded_payload(self, mock_clean_none):
        config = ConfigurationRestAPI(
            api_key="test_key",
            api_secret="test_secret",
            base_path="https://api.test.com",
            retries=3,
            backoff=1,
            timeout=5000,
            proxy=None,
            compression=False,
            https_agent=None,
            keep_alive=False,
        )

        timestamp = "2026-06-03T10:20:30.123Z"
        result = web3_signature(
            config=config,
            method="GET",
            path="/test/path",
            encoded_payload="",
            timestamp=timestamp,
            body={"foo": "bar"},
        )

        expected_pre_hash = '2026-06-03T10:20:30.123ZGET/build/test/path{"foo":"bar"}'
        expected_signature = b64encode(
            hmac.new(
                config.api_secret.encode("utf-8"),
                expected_pre_hash.encode("utf-8"),
                hashlib.sha256,
            ).digest()
        ).decode("utf-8")

        self.assertEqual(result, expected_signature)


class TestShouldRetryRequest(unittest.TestCase):
    def test_retry_on_retriable_status_code(self):
        error = Mock(response=Mock(status_code=500))
        self.assertTrue(should_retry_request(error, method="GET", retries_left=3))

        error.response.status_code = 502
        self.assertTrue(should_retry_request(error, method="DELETE", retries_left=2))

        error.response.status_code = 503
        self.assertTrue(should_retry_request(error, method="GET", retries_left=1))

        error.response.status_code = 504
        self.assertTrue(should_retry_request(error, method="DELETE", retries_left=1))

    def test_no_retry_on_non_retriable_status_code(self):
        error = Mock(response=Mock(status_code=400))
        self.assertFalse(should_retry_request(error, method="GET", retries_left=3))

        error.response.status_code = 401
        self.assertFalse(should_retry_request(error, method="DELETE", retries_left=2))

        error.response.status_code = 404
        self.assertFalse(should_retry_request(error, method="GET", retries_left=1))

        error.response.status_code = 200
        self.assertFalse(should_retry_request(error, method="DELETE", retries_left=1))

    def test_no_retry_on_non_retriable_method(self):
        error = Mock(response=Mock(status_code=500))
        self.assertFalse(should_retry_request(error, method="POST", retries_left=3))
        self.assertFalse(should_retry_request(error, method="PUT", retries_left=3))

    def test_no_retry_when_no_retries_left(self):
        error = Mock(response=Mock(status_code=500))
        self.assertFalse(should_retry_request(error, method="GET", retries_left=0))

        error.response.status_code = 503
        self.assertFalse(should_retry_request(error, method="DELETE", retries_left=-1))

    def test_retry_on_no_response_attribute(self):
        error = Mock(response=None)
        self.assertTrue(should_retry_request(error, method="GET", retries_left=3))

    def test_no_delete_retry_when_the_request_may_have_been_applied(self):
        error = requests.ReadTimeout("read timed out")
        self.assertTrue(should_retry_request(error, method="GET", retries_left=3))
        self.assertFalse(should_retry_request(error, method="DELETE", retries_left=3))

        error = requests.ConnectionError("connection aborted")
        self.assertFalse(should_retry_request(error, method="DELETE", retries_left=3))

    def test_delete_retry_when_the_request_never_reached_the_server(self):
        error = requests.ConnectTimeout("connect timed out")
        self.assertTrue(should_retry_request(error, method="DELETE", retries_left=3))

        refused = requests.ConnectionError(
            Mock(reason=NewConnectionError(None, "connection refused"))
        )
        self.assertTrue(should_retry_request(refused, method="DELETE", retries_left=3))

    def test_no_retry_when_method_is_none(self):
        error = Mock(response=Mock(status_code=500))
        self.assertFalse(should_retry_request(error, method=None, retries_left=3))

    def test_no_retry_when_retries_left_is_none(self):
        error = Mock(response=Mock(status_code=500))
        self.assertFalse(should_retry_request(error, method="GET", retries_left=None))


class TestSendRequest(unittest.TestCase):
    def setUp(self):
        self.session = Mock(spec=requests.Session)
        self.configuration = ConfigurationRestAPI(
            api_key="test_key",
            api_secret="test_secret",
            base_path="https://api.test.com",
            retries=3,
            backoff=1,
            timeout=5000,
            proxy=None,
            compression=False,
            https_agent=None,
            keep_alive=False,
        )
        self.method = "GET"
        self.path = "/test"
        self.url = f"{self.configuration.base_path}{self.path}"

    @patch("binance_common.utils.encoded_string", side_effect=lambda x: x)
    @patch("binance_common.utils.clean_none_value", side_effect=lambda x: x)
    @patch("binance_common.utils.parse_rate_limit_headers", return_value=[])
    @patch("binance_common.utils.get_timestamp", return_value=1234567890)
    @patch("binance_common.utils.get_signature", return_value="signed_signature")
    def test_signed_request(
        self,
        mock_get_signature,
        mock_get_timestamp,
        mock_parse_rate_limits,
        mock_clean_none,
        mock_encoded_string,
    ):
        """Test signed request includes signature and timestamp."""
        mock_response = Mock(status_code=200)
        mock_response.json.return_value = {"success": True}
        mock_response.text = json.dumps({"success": True})

        self.session.request.return_value = mock_response

        response = send_request(
            self.session,
            self.configuration,
            self.method,
            self.path,
            payload={"param": "value"},
            is_signed=True,
        )

        self.assertEqual(response.data(), {"success": True})
        self.assertEqual(response.status, 200)
        self.assertEqual(response.headers, mock_response.headers)
        self.assertEqual(response.status, 200)

        self.session.request.assert_called_once()
        _, kwargs = self.session.request.call_args

        self.assertIn("timestamp", kwargs["params"])
        self.assertIn("signature", kwargs["params"])
        self.assertEqual(kwargs["params"]["timestamp"], 1234567890)
        self.assertEqual(kwargs["params"]["signature"], "signed_signature")

    @patch("binance_common.utils.encoded_string", side_effect=lambda x: x)
    @patch("binance_common.utils.clean_none_value", side_effect=lambda x: x)
    @patch("binance_common.utils.parse_rate_limit_headers", return_value=[])
    def test_successful_request(
        self, mock_parse_rate_limits, mock_clean_none, mock_encoded_string
    ):
        """Test successful request (200 response)."""
        mock_response = Mock(status_code=200)
        mock_response.json.return_value = {"success": True}
        mock_response.text = json.dumps({"success": True})

        self.session.request.return_value = mock_response

        response = send_request(
            self.session, self.configuration, self.method, self.path, {"param": "value"}
        )

        self.assertEqual(response.data(), {"success": True})
        self.assertEqual(response.status, 200)
        self.assertEqual(response.headers, mock_response.headers)
        self.assertEqual(response.rate_limits, [])

        headers = self.configuration.base_headers
        headers["Connection"] = "close"

        self.session.request.assert_called_once_with(
            method=self.method,
            url=self.url,
            params={"param": "value"},
            headers=headers,
            timeout=5,
            proxies=None,
            data=None,
        )

    @patch("binance_common.utils.encoded_string", side_effect=lambda x: x)
    @patch("binance_common.utils.clean_none_value", side_effect=lambda x: x)
    @patch("binance_common.utils.parse_rate_limit_headers", return_value=[])
    def test_successful_request_empty_array_response(
        self, mock_parse_rate_limits, mock_clean_none, mock_encoded_string
    ):
        """Test successful request (200 response)."""
        mock_response = Mock(status_code=200)
        mock_response.json.return_value = []
        mock_response.text = json.dumps([])

        self.session.request.return_value = mock_response

        response = send_request(
            self.session, self.configuration, self.method, self.path, {"param": "value"}
        )

        self.assertEqual(response.data(), [])
        self.assertEqual(response.status, 200)
        self.assertEqual(response.headers, mock_response.headers)
        self.assertEqual(response.rate_limits, [])

        headers = self.configuration.base_headers
        headers["Connection"] = "close"

        self.session.request.assert_called_once_with(
            method=self.method,
            url=self.url,
            params={"param": "value"},
            headers=headers,
            timeout=5,
            proxies=None,
            data=None,
        )

    @patch("binance_common.utils.encoded_string", side_effect=lambda x: x)
    @patch("binance_common.utils.clean_none_value", side_effect=lambda x: x)
    def test_client_errors(self, mock_clean_none, mock_encoded_string):
        """Test 400-499 errors raising appropriate exceptions."""
        error_cases = {
            400: BadRequestError,
            401: UnauthorizedError,
            403: ForbiddenError,
            404: NotFoundError,
            418: RateLimitBanError,
            429: TooManyRequestsError,
        }

        for status, exception in error_cases.items():
            with self.subTest(status=status):
                mock_response = Mock(
                    status_code=status, headers={"Content-Type": "application/json"}
                )

                mock_response.json.return_value = {
                    "msg": f"Error {status}",
                    "code": 10001,
                }
                self.session.request.return_value = mock_response

                with self.assertRaises(exception) as context:
                    send_request(
                        self.session, self.configuration, self.method, self.path, {}
                    )

                self.assertEqual(context.exception.error_message, f"Error {status}")
                self.assertEqual(context.exception.status_code, 10001)

                mock_response.json.return_value = {}
                self.session.request.return_value = mock_response

                with self.assertRaises(exception) as context:
                    send_request(
                        self.session, self.configuration, self.method, self.path, {}
                    )

                self.assertEqual(
                    context.exception.error_message, exception().error_message
                )
                self.assertIsNone(getattr(context.exception, "status_code", None))

    @patch("binance_common.utils.encoded_string", side_effect=lambda x: x)
    @patch("binance_common.utils.clean_none_value", side_effect=lambda x: x)
    def test_rate_limit_errors_expose_retry_after(
        self, mock_clean_none, mock_encoded_string
    ):
        cases = {418: RateLimitBanError, 429: TooManyRequestsError}

        for status, exception in cases.items():
            for header, expected in (
                ({"Retry-After": "30"}, 30),
                ({"retry-after": "30"}, 30),
                ({}, None),
                ({"Retry-After": "Wed, 21 Oct 2015 07:28:00 GMT"}, None),
            ):
                with self.subTest(status=status, header=header):
                    mock_response = Mock(
                        status_code=status,
                        headers={"Content-Type": "application/json", **header},
                    )
                    mock_response.json.return_value = {"msg": "Too many requests"}
                    self.session.request.return_value = mock_response

                    with self.assertRaises(exception) as context:
                        send_request(
                            self.session, self.configuration, self.method, self.path, {}
                        )

                    self.assertEqual(context.exception.retry_after, expected)

    @patch("binance_common.utils.encoded_string", side_effect=lambda x: x)
    @patch("binance_common.utils.clean_none_value", side_effect=lambda x: x)
    def test_server_errors(self, mock_clean_none, mock_encoded_string):
        """Test 500-599 server errors raising ServerError."""
        for status in [500, 502, 503, 504]:
            with self.subTest(status=status):
                mock_response = Mock(status_code=status)
                mock_response.json.return_value = {"msg": "Server Error"}
                self.session.request.return_value = mock_response

                with self.assertRaises(ServerError) as context:
                    send_request(
                        self.session, self.configuration, self.method, self.path, {}
                    )

                self.assertEqual(str(context.exception), f"Server error: {status}")

    @patch("binance_common.utils.encoded_string", side_effect=lambda x: x)
    @patch("binance_common.utils.clean_none_value", side_effect=lambda x: x)
    @patch(
        "binance_common.utils.should_retry_request",
        side_effect=lambda e, m, r: r > 0
        and (getattr(e, "response", None) is None or e.response.status_code != 500),
    )
    @patch("time.sleep", return_value=None)
    def test_network_error_with_retry(
        self, mock_sleep, mock_should_retry, mock_clean_none, mock_encoded_string
    ):
        """Test request retrying on network errors."""

        mock_response = Mock(status_code=500)
        self.session.request.side_effect = [
            requests.RequestException("Network Error"),
            mock_response,
        ]

        with self.assertRaises(ServerError):
            send_request(self.session, self.configuration, self.method, self.path, {})

    @patch("binance_common.utils.encoded_string", side_effect=lambda x: x)
    @patch("binance_common.utils.clean_none_value", side_effect=lambda x: x)
    @patch("binance_common.utils.should_retry_request", return_value=False)
    def test_network_error_no_retry(
        self, mock_should_retry, mock_clean_none, mock_encoded_string
    ):
        """Test request failure when retry is not allowed."""
        self.session.request.side_effect = requests.RequestException("Network Error")

        with self.assertRaises(NetworkError) as context:
            send_request(self.session, self.configuration, self.method, self.path, {})

        self.assertEqual(str(context.exception), "Network error: Network Error")
        self.assertEqual(mock_should_retry.call_count, 1)

    @patch("binance_common.utils.encoded_string", side_effect=lambda x: x)
    @patch("binance_common.utils.clean_none_value", side_effect=lambda x: x)
    @patch("time.sleep", return_value=None)
    def test_network_error_retries_configured_times(
        self, mock_sleep, mock_clean_none, mock_encoded_string
    ):
        """Test a network error being retried exactly `retries` times."""
        for retries in [0, 1, 3]:
            with self.subTest(retries=retries):
                self.session.request.reset_mock()
                self.session.request.side_effect = requests.ConnectionError("boom")
                self.configuration.retries = retries

                with self.assertRaises(NetworkError):
                    send_request(
                        self.session, self.configuration, self.method, self.path, {}
                    )

                self.assertEqual(self.session.request.call_count, retries + 1)

    @patch("binance_common.utils.encoded_string", side_effect=lambda x: x)
    @patch("binance_common.utils.clean_none_value", side_effect=lambda x: x)
    @patch("time.sleep", return_value=None)
    def test_server_error_retries_configured_times(
        self, mock_sleep, mock_clean_none, mock_encoded_string
    ):
        """Test a retriable 5xx being retried exactly `retries` times."""
        for status in [500, 502, 503, 504]:
            for retries in [0, 1, 3]:
                with self.subTest(status=status, retries=retries):
                    self.session.request.reset_mock()
                    self.session.request.side_effect = None
                    self.session.request.return_value = Mock(status_code=status)
                    self.configuration.retries = retries

                    with self.assertRaises(ServerError) as context:
                        send_request(
                            self.session, self.configuration, self.method, self.path, {}
                        )

                    self.assertEqual(context.exception.status_code, status)
                    self.assertEqual(self.session.request.call_count, retries + 1)

    @patch("binance_common.utils.encoded_string", side_effect=lambda x: x)
    @patch("binance_common.utils.clean_none_value", side_effect=lambda x: x)
    @patch("binance_common.utils.parse_rate_limit_headers", return_value=[])
    @patch("time.sleep", return_value=None)
    def test_server_error_recovers_after_retry(
        self, mock_sleep, mock_parse_rate_limits, mock_clean_none, mock_encoded_string
    ):
        """Test a request succeeding after a retried 5xx response."""
        success = Mock(status_code=200, headers={}, text='{"ok": true}')
        self.session.request.side_effect = [Mock(status_code=503), success]

        response = send_request(
            self.session, self.configuration, self.method, self.path, {}
        )

        self.assertEqual(response.data(), {"ok": True})
        self.assertEqual(self.session.request.call_count, 2)
        mock_sleep.assert_called_once_with(self.configuration.backoff / 1000)

    @patch("binance_common.utils.encoded_string", side_effect=lambda x: x)
    @patch("binance_common.utils.clean_none_value", side_effect=lambda x: x)
    @patch("time.sleep", return_value=None)
    def test_server_error_not_retried(
        self, mock_sleep, mock_clean_none, mock_encoded_string
    ):
        """Test non-retriable 5xx statuses and methods not being retried."""
        for method, status in [("POST", 503), ("PUT", 500), ("GET", 501)]:
            with self.subTest(method=method, status=status):
                self.session.request.reset_mock()
                self.session.request.side_effect = None
                self.session.request.return_value = Mock(status_code=status)

                with self.assertRaises(ServerError):
                    send_request(
                        self.session, self.configuration, method, self.path, {}
                    )

                self.assertEqual(self.session.request.call_count, 1)
        mock_sleep.assert_not_called()

    @patch("binance_common.utils.encoded_string", side_effect=lambda x: x)
    @patch("binance_common.utils.clean_none_value", side_effect=lambda x: x)
    def test_correct_headers_and_proxies(self, mock_clean_none, mock_encoded_string):
        """Ensure correct headers and proxies are used in request."""
        self.configuration.proxy = {
            "protocol": "https",
            "host": "127.0.0.1",
            "port": 8080,
        }
        self.configuration.compression = True

        mock_response = Mock(status_code=200)
        mock_response.json.return_value = {"success": True}
        mock_response.headers = {"x-mbx-used-weight-1m": "10"}
        mock_response.text = json.dumps({"success": True})
        self.session.request.return_value = mock_response

        send_request(self.session, self.configuration, self.method, self.path, {})

        self.session.request.assert_called_once()
        _, kwargs = self.session.request.call_args

        self.assertEqual(kwargs["headers"]["Accept-Encoding"], "gzip, deflate, br")
        self.assertEqual(
            kwargs["proxies"],
            {"http": "https://127.0.0.1:8080", "https": "https://127.0.0.1:8080"},
        )

    @patch("binance_common.utils.encoded_string", side_effect=lambda x: x)
    @patch("binance_common.utils.clean_none_value", side_effect=lambda x: x)
    @patch("binance_common.utils.should_retry_request", return_value=False)
    def test_request_fails_after_retries(
        self, mock_should_retry, mock_clean_none, mock_encoded_string
    ):
        """Ensure request fails after max retries are exhausted."""
        self.configuration.retries = 2
        self.session.request.side_effect = requests.RequestException("Final Failure")

        with self.assertRaises(NetworkError) as context:
            send_request(self.session, self.configuration, self.method, self.path, {})

        self.assertEqual(str(context.exception), "Network error: Final Failure")

    @patch("binance_common.utils.encoded_string", side_effect=lambda x: x)
    @patch("binance_common.utils.clean_none_value", side_effect=lambda x: x)
    @patch("binance_common.utils.get_timestamp", return_value=1234567890)
    @patch("binance_common.utils.get_signature", return_value="signed_signature")
    def test_request_with_body(
        self,
        mock_get_signature,
        mock_get_timestamp,
        mock_clean_none,
        mock_encoded_string,
    ):
        mock_response = Mock(status_code=200)
        mock_response.json.return_value = {"success": True}
        mock_response.text = json.dumps({"success": True})
        mock_response.headers = {}
        self.session.request.return_value = mock_response

        body_data = {"field1": "value1", "field2": "value2"}

        response = send_request(
            self.session,
            self.configuration,
            "POST",
            self.path,
            payload={"param": "value"},
            body=body_data,
            is_signed=True,
        )

        self.assertEqual(response.data(), {"success": True})
        self.session.request.assert_called_once()
        _, kwargs = self.session.request.call_args

        self.assertEqual(kwargs["data"], body_data)
        expected_signature_payload = {
            "param": "value",
            **body_data,
            "timestamp": 1234567890,
            "signature": "signed_signature",
        }
        self.assertEqual(kwargs["params"], expected_signature_payload)

    @patch("binance_common.utils.encoded_string", side_effect=lambda x: x)
    @patch("binance_common.utils.clean_none_value", side_effect=lambda x: x)
    @patch("binance_common.utils.get_timestamp", return_value=1234567890)
    @patch("binance_common.utils.get_signature", return_value="signed_signature")
    def test_signed_request_keeps_user_provided_timestamp(
        self,
        mock_get_signature,
        mock_get_timestamp,
        mock_clean_none,
        mock_encoded_string,
    ):
        """A timestamp passed in the payload is signed as-is instead of being overwritten."""
        mock_response = Mock(status_code=200)
        mock_response.json.return_value = {"success": True}
        mock_response.text = json.dumps({"success": True})
        mock_response.headers = {}
        self.session.request.return_value = mock_response

        send_request(
            self.session,
            self.configuration,
            self.method,
            self.path,
            payload={"param": "value", "timestamp": 1111111111},
            is_signed=True,
        )

        mock_get_timestamp.assert_not_called()
        _, kwargs = self.session.request.call_args

        self.assertEqual(
            kwargs["params"],
            {
                "param": "value",
                "timestamp": 1111111111,
                "signature": "signed_signature",
            },
        )

    @patch("binance_common.utils.encoded_string", side_effect=lambda x: x)
    @patch("binance_common.utils.clean_none_value", side_effect=lambda x: x)
    @patch("binance_common.utils.parse_rate_limit_headers", return_value=[])
    @patch("binance_common.utils.get_timestamp", side_effect=[1000, 2000])
    @patch("binance_common.utils.get_signature", side_effect=["sig_1", "sig_2"])
    @patch("time.sleep", return_value=None)
    def test_signed_request_is_resigned_on_retry(
        self,
        mock_sleep,
        mock_get_signature,
        mock_get_timestamp,
        mock_parse_rate_limits,
        mock_clean_none,
        mock_encoded_string,
    ):
        """A retried signed request gets a fresh timestamp and signature."""
        payload = {"param": "value"}
        success = Mock(status_code=200, headers={}, text='{"success": true}')
        self.session.request.side_effect = [Mock(status_code=503), success]

        send_request(
            self.session,
            self.configuration,
            self.method,
            self.path,
            payload=payload,
            is_signed=True,
        )

        params = [c.kwargs["params"] for c in self.session.request.call_args_list]
        self.assertEqual(
            params,
            [
                {"param": "value", "timestamp": 1000, "signature": "sig_1"},
                {"param": "value", "timestamp": 2000, "signature": "sig_2"},
            ],
        )
        self.assertEqual(payload, {"param": "value"})

    @patch("binance_common.utils.encoded_string", side_effect=lambda x: x)
    @patch("binance_common.utils.clean_none_value", side_effect=lambda x: x)
    @patch("binance_common.utils.parse_rate_limit_headers", return_value=[])
    @patch("binance_common.utils.get_timestamp", return_value=1234567890)
    @patch("binance_common.utils.get_signature", return_value="signed_signature")
    @patch("time.sleep", return_value=None)
    def test_signed_request_retry_keeps_user_provided_timestamp(
        self,
        mock_sleep,
        mock_get_signature,
        mock_get_timestamp,
        mock_parse_rate_limits,
        mock_clean_none,
        mock_encoded_string,
    ):
        """A timestamp passed in the payload is kept on every retry."""
        success = Mock(status_code=200, headers={}, text='{"success": true}')
        self.session.request.side_effect = [
            requests.ConnectionError("boom"),
            success,
        ]

        send_request(
            self.session,
            self.configuration,
            self.method,
            self.path,
            payload={"param": "value", "timestamp": 1111111111},
            is_signed=True,
        )

        mock_get_timestamp.assert_not_called()
        self.assertEqual(mock_get_signature.call_count, 2)
        for c in self.session.request.call_args_list:
            self.assertEqual(c.kwargs["params"]["timestamp"], 1111111111)

    def test_request_sends_decimal_params_in_fixed_point(self):
        """Decimal prices and quantities leave the client in fixed-point notation."""
        mock_response = Mock(status_code=200, headers={}, text='{"success": true}')
        self.session.request.return_value = mock_response

        send_request(
            self.session,
            self.configuration,
            self.method,
            self.path,
            {"price": Decimal("1E-8"), "quantity": Decimal("1.2300")},
        )

        _, kwargs = self.session.request.call_args
        self.assertEqual(
            kwargs["params"],
            urlencode(
                {"price": "0.00000001", "quantity": "1.2300"},
                doseq=True,
            ),
        )
        self.assertNotRegex(kwargs["params"], r"\dE[+-]")


class TestParseRateLimitHeaders(unittest.TestCase):
    def test_parse_used_weight_header(self):
        """Test parsing 'x-mbx-used-weight-*' headers"""
        headers = {"x-mbx-used-weight-1m": "100"}

        expected_output: List[RateLimit] = [
            RateLimit(
                rateLimitType="REQUEST_WEIGHT",
                interval="MINUTE",
                intervalNum=1,
                count=100,
                retryAfter=None,
            )
        ]

        self.assertEqual(parse_rate_limit_headers(headers), expected_output)

    def test_parse_order_count_header(self):
        """Test parsing 'x-mbx-order-count-*' headers"""
        headers = {"x-mbx-order-count-5s": "50"}

        expected_output: List[RateLimit] = [
            RateLimit(
                rateLimitType="ORDERS",
                interval="SECOND",
                intervalNum=5,
                count=50,
                retryAfter=None,
            )
        ]

        self.assertEqual(parse_rate_limit_headers(headers), expected_output)

    def test_parse_multiple_headers(self):
        """Test parsing multiple rate limit headers"""
        headers = {
            "x-mbx-used-weight-1m": "100",
            "x-mbx-order-count-5s": "50",
            "x-mbx-used-weight-1h": "5000",
        }

        expected_output: List[RateLimit] = [
            RateLimit(
                rateLimitType="REQUEST_WEIGHT",
                interval="MINUTE",
                intervalNum=1,
                count=100,
                retryAfter=None,
            ),
            RateLimit(
                rateLimitType="ORDERS",
                interval="SECOND",
                intervalNum=5,
                count=50,
                retryAfter=None,
            ),
            RateLimit(
                rateLimitType="REQUEST_WEIGHT",
                interval="HOUR",
                intervalNum=1,
                count=5000,
                retryAfter=None,
            ),
        ]

        self.assertEqual(parse_rate_limit_headers(headers), expected_output)

    def test_parse_retry_after_header(self):
        """Test parsing 'retry-after' header"""
        headers = {
            "x-mbx-used-weight-1m": "200",
            "retry-after": "10",
        }

        expected_output: List[RateLimit] = [
            RateLimit(
                rateLimitType="REQUEST_WEIGHT",
                interval="MINUTE",
                intervalNum=1,
                count=200,
                retryAfter=10,
            )
        ]

        self.assertEqual(parse_rate_limit_headers(headers), expected_output)

    def test_parse_invalid_headers(self):
        """Test handling of malformed or irrelevant headers"""
        headers = {
            "x-mbx-used-weight-xyz": "200",
            "x-mbx-order-count-5y": "50",
            "some-other-header": "123",
        }

        expected_output: List[RateLimit] = []

        self.assertEqual(parse_rate_limit_headers(headers), expected_output)

    def test_parse_empty_headers(self):
        """Test handling of empty headers"""
        headers = {}

        expected_output: List[RateLimit] = []

        self.assertEqual(parse_rate_limit_headers(headers), expected_output)

    def test_parse_none_values(self):
        """Test handling of headers with None values"""
        headers = {
            "x-mbx-used-weight-1m": None,
            "x-mbx-order-count-1h": "100",
        }

        expected_output: List[RateLimit] = [
            RateLimit(
                rateLimitType="ORDERS",
                interval="HOUR",
                intervalNum=1,
                count=100,
                retryAfter=None,
            )
        ]

        self.assertEqual(parse_rate_limit_headers(headers), expected_output)


class TestParseProxies(unittest.TestCase):
    def test_parse_full_proxy_with_auth(self):
        """Test parsing a full proxy configuration with authentication"""
        proxy_config = {
            "protocol": "http",
            "host": "proxyserver.com",
            "port": 8080,
            "auth": {"username": "user", "password": "pass"},
        }

        expected_output = {
            "https": "http://user:pass@proxyserver.com:8080",
            "http": "http://user:pass@proxyserver.com:8080",
        }

        self.assertEqual(parse_proxies(proxy_config), expected_output)

    def test_parse_proxy_without_auth(self):
        """Test parsing a proxy configuration without authentication"""
        proxy_config = {
            "protocol": "http",
            "host": "proxyserver.com",
            "port": 8080,
        }

        expected_output = {
            "https": "http://proxyserver.com:8080",
            "http": "http://proxyserver.com:8080",
        }

        self.assertEqual(parse_proxies(proxy_config), expected_output)

    def test_parse_proxy_with_missing_protocol(self):
        """Test proxy configuration with missing protocol (defaults to https)"""
        proxy_config = {
            "host": "proxyserver.com",
            "port": 8080,
        }

        expected_output = {
            "https": "https://proxyserver.com:8080",
            "http": "https://proxyserver.com:8080",
        }

        self.assertEqual(parse_proxies(proxy_config), expected_output)

    def test_parse_proxy_with_missing_host(self):
        """Test proxy configuration with missing host"""
        proxy_config = {
            "protocol": "http",
            "port": 8080,
        }

        expected_output = {
            "https": "http://:8080",
            "http": "http://:8080",
        }

        self.assertEqual(parse_proxies(proxy_config), expected_output)

    def test_parse_proxy_with_missing_port(self):
        """Test proxy configuration with missing port"""
        proxy_config = {
            "protocol": "http",
            "host": "proxyserver.com",
        }

        expected_output = {
            "https": "http://proxyserver.com:",
            "http": "http://proxyserver.com:",
        }

        self.assertEqual(parse_proxies(proxy_config), expected_output)

    def test_parse_proxy_none(self):
        """Test parsing a None proxy config (should return None)"""
        self.assertIsNone(parse_proxies(None))

    def test_parse_proxy_empty_dict(self):
        """Test parsing an empty dictionary (should return None)"""
        self.assertIsNone(parse_proxies({}))

    def test_parse_proxy_with_integer_port(self):
        """Test handling of integer port"""
        proxy_config = {
            "protocol": "http",
            "host": "proxyserver.com",
            "port": 8080,
        }

        expected_output = {
            "https": "http://proxyserver.com:8080",
            "http": "http://proxyserver.com:8080",
        }

        self.assertEqual(parse_proxies(proxy_config), expected_output)

    def test_parse_proxy_encodes_reserved_characters_in_credentials(self):
        """Test that credentials with URL-reserved characters are percent-encoded"""
        proxy_config = {
            "protocol": "http",
            "host": "proxy.local",
            "port": 8080,
            "auth": {"username": "us@r", "password": "p#ss/w?%41rd"},
        }

        self.assertEqual(
            parse_proxies(proxy_config)["http"],
            "http://us%40r:p%23ss%2Fw%3F%2541rd@proxy.local:8080",
        )

    def test_parse_proxy_credentials_round_trip(self):
        """Test that the proxy URL gives back the original credentials, as aiohttp reads them"""
        from yarl import URL

        url = URL(
            parse_proxies(
                {
                    "protocol": "http",
                    "host": "proxy.local",
                    "port": 8080,
                    "auth": {"username": "us@r", "password": "p#ss/w%41rd"},
                }
            )["http"]
        )

        self.assertEqual((url.host, url.port), ("proxy.local", 8080))
        self.assertEqual((url.user, url.password), ("us@r", "p#ss/w%41rd"))

    def test_rest_request_sends_reserved_characters_in_proxy_password(self):
        """Test that a REST request through a proxy sends the password unchanged"""
        import threading
        from http.server import BaseHTTPRequestHandler, HTTPServer

        for password in ["pa#ss", "pa/ss", "pa?ss", "pa%41ss"]:
            with self.subTest(password=password):
                seen = {}

                class Proxy(BaseHTTPRequestHandler):
                    def do_GET(self):
                        seen["auth"] = self.headers.get("Proxy-Authorization")
                        body = b"{}"
                        self.send_response(200)
                        self.send_header("Content-Type", "application/json")
                        self.send_header("Content-Length", str(len(body)))
                        self.end_headers()
                        self.wfile.write(body)

                    def log_message(self, *args):
                        pass

                server = HTTPServer(("127.0.0.1", 0), Proxy)
                threading.Thread(target=server.serve_forever, daemon=True).start()
                try:
                    config = ConfigurationRestAPI(
                        base_path="http://api.binance.invalid",
                        retries=0,
                        proxy={
                            "protocol": "http",
                            "host": "127.0.0.1",
                            "port": server.server_port,
                            "auth": {"username": "user", "password": password},
                        },
                    )
                    send_request(requests.Session(), config, "GET", "/api/v3/time")
                finally:
                    server.shutdown()
                    server.server_close()

                expected = "Basic " + b64encode(f"user:{password}".encode()).decode()
                self.assertEqual(seen.get("auth"), expected)


class TestWsStreamsPlaceholder(unittest.TestCase):
    def test_replace_single_placeholder(self):
        stream = "<symbol>@depth"
        params = {"symbol": "BTCUSDT"}
        result = ws_streams_placeholder(stream, params)
        self.assertEqual(result, "btcusdt@depth")

    def test_replace_multiple_placeholders(self):
        stream = "<symbol>@depth<update_speed>"
        params = {"symbol": "BTCUSDT", "update_speed": "100ms"}
        result = ws_streams_placeholder(stream, params)
        self.assertEqual(result, "btcusdt@depth@100ms")

    def test_ignore_none_values(self):
        stream = "<symbol>@depth<update_speed>"
        params = {"symbol": "BTCUSDT", "update_speed": None}
        result = ws_streams_placeholder(stream, params)
        self.assertEqual(result, "btcusdt@depth")

    def test_format_with_dashes_and_case_insensitivity(self):
        stream = "<SYMBOL>@depth<update-speed>"
        params = {"symbol": "BTCUSDT", "update_speed": "100ms"}
        result = ws_streams_placeholder(stream, params)
        self.assertEqual(result, "btcusdt@depth@100ms")

    def test_placeholder_not_found_in_params(self):
        stream = "<symbol>@depth<missing>"
        params = {"symbol": "BTCUSDT"}
        result = ws_streams_placeholder(stream, params)
        self.assertEqual(result, "btcusdt@depth")

    def test_pair_is_lowercased_like_symbol(self):
        stream = "<pair>_<contractType>@continuousKline_<interval>"
        params = {"pair": "BTCUSDT", "contract_type": "perpetual", "interval": "1m"}
        result = ws_streams_placeholder(stream, params)
        self.assertEqual(result, "btcusdt_perpetual@continuousKline_1m")

        stream = "<pair>@indexPrice<updateSpeed>"
        params = {"pair": "BTCUSD", "update_speed": "1s"}
        result = ws_streams_placeholder(stream, params)
        self.assertEqual(result, "btcusd@indexPrice@1s")

    def test_underlying_is_lowercased_like_symbol(self):
        stream = "<underlying>@openInterest@<expirationDate>"
        params = {"underlying": "ETHUSDT", "expiration_date": "221125"}
        result = ws_streams_placeholder(stream, params)
        self.assertEqual(result, "ethusdt@openInterest@221125")

    def test_pair_and_underlying_case_preserved_when_requested(self):
        stream = "<pair>_<contractType>@continuousKline_<interval>"
        params = {"pair": "BTCUSDT", "contract_type": "perpetual", "interval": "1m"}
        result = ws_streams_placeholder_preserve_case(stream, params)
        self.assertEqual(result, "BTCUSDT_perpetual@continuousKline_1m")

    def test_evm_contract_address_is_lowercased(self):
        stream = "came@<contractAddress>@<chainId>@kline_<interval>"
        params = {
            "contract_address": "0x4FA7C69A7B69F8BC48233024D546BC299D6B03BF",
            "chain_id": "56",
            "interval": "1m",
        }
        result = ws_streams_placeholder(stream, params)
        self.assertEqual(
            result, "came@0x4fa7c69a7b69f8bc48233024d546bc299d6b03bf@56@kline_1m"
        )

    def test_non_evm_contract_address_keeps_its_case(self):
        stream = "came@<contractAddress>@<chainId>@kline_<interval>"
        params = {
            "contract_address": "G7vQWurMkMMm2dU3iZpXYFTHT9Biio4F4gZCrwFpKNwG",
            "chain_id": "CT_501",
            "interval": "1m",
        }
        result = ws_streams_placeholder(stream, params)
        self.assertEqual(
            result,
            "came@G7vQWurMkMMm2dU3iZpXYFTHT9Biio4F4gZCrwFpKNwG@CT_501@kline_1m",
        )

    def test_enum_values_are_unwrapped(self):
        class IntervalEnum(Enum):
            INTERVAL_1m = "1m"

        class ContractTypeEnum(Enum):
            NEXT_QUARTER = "next_quarter"

        class WindowSizeEnum(Enum):
            WINDOW_SIZE_1h = "1h"

        self.assertEqual(
            ws_streams_placeholder(
                "<symbol>@kline_<interval>",
                {"symbol": "BTCUSDT", "interval": IntervalEnum.INTERVAL_1m},
            ),
            "btcusdt@kline_1m",
        )
        self.assertEqual(
            ws_streams_placeholder(
                "<pair>_<contractType>@continuousKline_<interval>",
                {
                    "pair": "btcusdt",
                    "contract_type": ContractTypeEnum.NEXT_QUARTER,
                    "interval": IntervalEnum.INTERVAL_1m,
                },
            ),
            "btcusdt_next_quarter@continuousKline_1m",
        )
        self.assertEqual(
            ws_streams_placeholder(
                "<symbol>@ticker_<windowSize>",
                {"symbol": "BTCUSDT", "window_size": WindowSizeEnum.WINDOW_SIZE_1h},
            ),
            "btcusdt@ticker_1h",
        )


class TestWsStreamsPlaceholderPreserveCase(unittest.TestCase):
    def test_replace_single_placeholder(self):
        stream = "<symbol>@depth"
        params = {"symbol": "AAPL"}
        result = ws_streams_placeholder_preserve_case(stream, params)
        self.assertEqual(result, "AAPL@depth")

    def test_replace_multiple_placeholders(self):
        stream = "<symbol>@depth<update_speed>"
        params = {"symbol": "AAPL", "update_speed": "100ms"}
        result = ws_streams_placeholder_preserve_case(stream, params)
        self.assertEqual(result, "AAPL@depth@100ms")

    def test_ignore_none_values(self):
        stream = "<symbol>@depth<update_speed>"
        params = {"symbol": "AAPL", "update_speed": None}
        result = ws_streams_placeholder_preserve_case(stream, params)
        self.assertEqual(result, "AAPL@depth")

    def test_window_size_case_preserved(self):
        stream = "<symbol>@ticker_<windowSize>"
        params = {"symbol": "AAPL", "window_size": "1H"}
        result = ws_streams_placeholder_preserve_case(stream, params)
        self.assertEqual(result, "AAPL@ticker_1H")

    def test_placeholder_not_found_in_params(self):
        stream = "<symbol>@depth<missing>"
        params = {"symbol": "AAPL"}
        result = ws_streams_placeholder_preserve_case(stream, params)
        self.assertEqual(result, "AAPL@depth")


class TestParseWsRateLimitHeaders(unittest.TestCase):
    def test_parse_single_ratelimit_header(self):
        headers = [
            {
                "rateLimitType": "ORDERS",
                "interval": "SECOND",
                "intervalNum": 10,
                "limit": 50,
                "count": 12,
            }
        ]
        result = parse_ws_rate_limit_headers(headers)
        self.assertEqual(len(result), 1)

        rl = result[0]
        self.assertEqual(rl.rateLimitType, "ORDERS")
        self.assertEqual(rl.interval, "SECOND")
        self.assertEqual(rl.intervalNum, 10)
        self.assertEqual(rl.limit, 50)
        self.assertEqual(rl.count, 12)

    def test_parse_multiple_ratelimit_headers(self):
        headers = [
            {
                "rateLimitType": "ORDERS",
                "interval": "SECOND",
                "intervalNum": 10,
                "limit": 50,
                "count": 12,
            },
            {
                "rateLimitType": "ORDERS",
                "interval": "DAY",
                "intervalNum": 1,
                "limit": 160000,
                "count": 4043,
            },
            {
                "rateLimitType": "REQUEST_WEIGHT",
                "interval": "MINUTE",
                "intervalNum": 1,
                "limit": 6000,
                "count": 321,
            },
        ]
        result = parse_ws_rate_limit_headers(headers)
        self.assertEqual(len(result), 3)

        self.assertEqual(result[0].rateLimitType, "ORDERS")
        self.assertEqual(result[1].interval, "DAY")
        self.assertEqual(result[2].limit, 6000)
        self.assertEqual(result[2].count, 321)

    def test_missing_optional_count_defaults_to_zero(self):
        headers = [
            {
                "rateLimitType": "ORDERS",
                "interval": "MINUTE",
                "intervalNum": 1,
                "limit": 100,
            }
        ]
        result = parse_ws_rate_limit_headers(headers)
        self.assertEqual(result[0].count, 0)


class TestNormalizeQueryValues(unittest.TestCase):
    def test_convert_single_boolean(self):
        parsed = {"test": ["true"]}
        result = normalize_query_values(parsed)
        self.assertEqual(result["test"], True)

    def test_convert_multiple_numbers(self):
        parsed = {"nums": ["1", "2", "3"]}
        result = normalize_query_values(parsed)
        self.assertEqual(result["nums"], [1, 2, 3])

    def test_convert_float_and_int(self):
        parsed = {"int": ["5"], "float": ["3.14"]}
        result = normalize_query_values(parsed)
        self.assertEqual(result["int"], 5)
        self.assertEqual(result["float"], 3.14)

    def test_expected_types_override(self):
        parsed = {"a": ["1", "2"]}
        expected_types = {"a": int}
        result = normalize_query_values(parsed, expected_types)
        self.assertEqual(result["a"], [1, 2])

    def test_string_value(self):
        parsed = {"text": ["hello"]}
        result = normalize_query_values(parsed)
        self.assertEqual(result["text"], "hello")

    def test_strip_whitespace_and_case(self):
        parsed = {"flag": ["  FaLsE  "]}
        result = normalize_query_values(parsed)
        self.assertEqual(result["flag"], False)


class TestSanitizeHeaderValue(unittest.TestCase):
    def test_returns_simple_string_unchanged(self):
        self.assertEqual(sanitize_header_value("foo-bar"), "foo-bar")

    def test_throws_on_string_containing_CR(self):
        with self.assertRaises(ValueError) as context:
            sanitize_header_value("bad\rvalue")
        self.assertEqual(
            str(context.exception),
            'Invalid header value (contains CR/LF): "bad\rvalue"',
        )

    def test_throws_on_string_containing_LF(self):
        with self.assertRaises(ValueError) as context:
            sanitize_header_value("bad\nvalue")
        self.assertEqual(
            str(context.exception),
            'Invalid header value (contains CR/LF): "bad\nvalue"',
        )

    def test_returns_array_of_strings_when_clean(self):
        arr: List[str] = ["one", "two", "three"]
        self.assertEqual([sanitize_header_value(v) for v in arr], arr)

    def test_throws_if_any_element_in_array_contains_CRLF(self):
        arr: List[str] = ["good", "bad\nvalue", "also-good"]
        with self.assertRaises(ValueError) as context:
            [sanitize_header_value(v) for v in arr]
        self.assertEqual(
            str(context.exception),
            'Invalid header value (contains CR/LF): "bad\nvalue"',
        )


class TestParseCustomHeaders(unittest.TestCase):
    def test_returns_empty_dict_when_input_is_empty_or_none(self):
        assert parse_custom_headers({}) == {}
        assert parse_custom_headers(None) == {}

    def test_keeps_a_single_safe_header(self):
        input_data = {"X-Test": "ok"}
        assert parse_custom_headers(input_data) == {"X-Test": "ok"}

    def test_trims_whitespace_around_header_names(self):
        input_data = {"  X-Trim  ": "value"}
        assert parse_custom_headers(input_data) == {"X-Trim": "value"}

    def test_filters_out_forbidden_header_names_case_insensitive(self):
        input_data = {
            "Host": "example.com",
            "authorization": "token",
            "CoOkIe": "id=123",
            ":METHOD": "DELETE",
            "Good": "yes",
        }
        assert parse_custom_headers(input_data) == {"Good": "yes"}

    def test_drops_headers_whose_values_contain_CRLF(self):
        input_data = {
            "X-Bad": "evil\r\ninject",
            "X-Good": "safe",
        }
        assert parse_custom_headers(input_data) == {"X-Good": "safe"}

    def test_drops_entire_header_when_array_value_has_any_bad_entry(self):
        input_data = {
            "X-Mixed": ["clean", "bad\nentry"],
            "X-Also-Good": ["ok1", "ok2"],
        }
        assert parse_custom_headers(input_data) == {"X-Also-Good": ["ok1", "ok2"]}

    def test_allows_array_values_when_all_entries_are_clean(self):
        input_data = {"X-Array": ["one", "two", "three"]}
        assert parse_custom_headers(input_data) == {"X-Array": ["one", "two", "three"]}


class TestWsApiPayload(unittest.TestCase):
    def setUp(self):
        self.dummy_config = SimpleNamespace(
            api_key="test-api-key", api_secret="test-api-secret"
        )
        self.base_payload = {
            "params": {
                "some_param": "value",
                "list_param": [1, 2, 3],
                "dict_param": {"nested": "data"},
                "id": "123",
            }
        }

    def test_payload_with_api_key_and_signed(self):
        websocket_options = WebsocketApiOptions(
            api_key=True, skip_auth=False, is_signed=True, signer=None
        )
        expected_id = self.base_payload["params"]["id"]

        with patch(
            "binance_common.utils.websocket_api_signature",
            return_value={"signed": True},
        ) as mock_signature:
            result = ws_api_payload(
                self.dummy_config, self.base_payload, websocket_options
            )
            mock_signature.assert_called_once()

            assert result["id"] == expected_id
            assert result["params"] == {"signed": True}

    def test_payload_without_api_key(self):
        websocket_options = WebsocketApiOptions(
            api_key=False, skip_auth=False, is_signed=False, signer=None
        )
        expected_id = self.base_payload["params"]["id"]
        result = ws_api_payload(self.dummy_config, self.base_payload, websocket_options)

        assert "apiKey" not in result["params"]
        assert result["id"] == expected_id
        assert isinstance(result["params"]["listParam"], str)
        assert isinstance(result["params"]["dictParam"], str)
        assert result["params"]["someParam"] == "value"

    def test_payload_serializes_numeric_params_as_strings(self):
        websocket_options = WebsocketApiOptions(
            api_key=False, skip_auth=False, is_signed=False, signer=None
        )
        payload = {
            "params": {
                "quantity": 1,
                "price": Decimal("0.00000001"),
                "order_ids": [1, 2],
                "id": "123",
            }
        }
        result = ws_api_payload(self.dummy_config, payload, websocket_options)

        assert result == {
            "params": {
                "quantity": "1",
                "price": "0.00000001",
                "orderIds": "[1,2]",
            },
            "id": "123",
        }
        assert "E" not in result["params"]["price"]

    def test_payload_generates_new_id_if_missing(self):
        websocket_options = WebsocketApiOptions(
            api_key=True, skip_auth=False, is_signed=False, signer=None
        )
        payload_without_id = {"params": {}}

        with patch("binance_common.utils.get_uuid", return_value="generated-id"):
            result = ws_api_payload(
                self.dummy_config, payload_without_id, websocket_options
            )

            assert result["id"] == "generated-id"

    def test_payload_skips_auth_when_flagged(self):
        websocket_options = WebsocketApiOptions(
            api_key=True, skip_auth=True, is_signed=False, signer=None
        )
        result = ws_api_payload(self.dummy_config, self.base_payload, websocket_options)

        assert "apiKey" not in result["params"]

    def test_params_serialization(self):
        websocket_options = WebsocketApiOptions(
            api_key=False, skip_auth=False, is_signed=False, signer=None
        )

        result = ws_api_payload(self.dummy_config, self.base_payload, websocket_options)

        assert result["params"]["listParam"] == json.dumps(
            [1, 2, 3], separators=(",", ":")
        )
        assert result["params"]["dictParam"] == json.dumps(
            {"nested": "data"}, separators=(",", ":")
        )

    def test_payload_keeps_user_provided_timestamp_when_auth_is_skipped(self):
        """A timestamp passed in the params is not overwritten."""
        websocket_options = WebsocketApiOptions(
            api_key=True, skip_auth=True, is_signed=True, signer=None
        )
        payload = {"params": {"some_param": "value", "timestamp": 1111111111}}

        with patch("binance_common.utils.get_timestamp") as mock_get_timestamp:
            result = ws_api_payload(self.dummy_config, payload, websocket_options)

            mock_get_timestamp.assert_not_called()
            assert result["params"]["timestamp"] == "1111111111"


class TestWebsocketApiSignature(unittest.TestCase):
    def test_websocket_api_signature(self):
        dummy_config = SimpleNamespace(
            api_key="test-api-key", api_secret="test-api-secret"
        )
        payload = {"foo": "bar"}

        with patch(
            "binance_common.utils.get_timestamp", return_value=1234567890
        ), patch(
            "binance_common.utils.get_signature", return_value="mocked-signature"
        ) as mock_get_signature:

            result = websocket_api_signature(dummy_config, payload)

            assert isinstance(result, OrderedDict)
            assert result["apiKey"] == "test-api-key"
            assert result["timestamp"] == 1234567890
            assert result["foo"] == "bar"
            assert result["signature"] == "mocked-signature"

            mock_get_signature.assert_called_once()
            called_config, called_params, called_signer = mock_get_signature.call_args[
                0
            ]
            assert called_config == dummy_config
            assert "apiKey=test-api-key" in called_params
            assert "timestamp=1234567890" in called_params

    def test_websocket_api_signature_keeps_user_provided_timestamp(self):
        """A timestamp already in the payload is signed as-is."""
        dummy_config = SimpleNamespace(
            api_key="test-api-key", api_secret="test-api-secret"
        )
        payload = {"foo": "bar", "timestamp": 1111111111}

        with patch("binance_common.utils.get_timestamp") as mock_get_timestamp, patch(
            "binance_common.utils.get_signature", return_value="mocked-signature"
        ) as mock_get_signature:

            result = websocket_api_signature(dummy_config, payload)

            mock_get_timestamp.assert_not_called()
            assert result["timestamp"] == 1111111111

            _, called_params, _ = mock_get_signature.call_args[0]
            assert "timestamp=1111111111" in called_params


class EventA(BaseModel):
    x: int
    y: str


class EventB(BaseModel):
    a: float
    b: Optional[str]


class UserResponse(BaseModel):
    one_of_schemas: list[str] = ["EventA", "EventB"]
    oneof_schema_eventa_validator: Optional[EventA] = None
    oneof_schema_eventb_validator: Optional[EventB] = None
    actual_instance: Union[EventA, EventB, dict]


class OrderTradeUpdate(BaseModel):
    """Futures `ORDER_TRADE_UPDATE` event."""

    e: Optional[str] = None
    E: Optional[int] = None
    i: Optional[int] = None


class ListenKeyExpired(BaseModel):
    """Futures `listenKeyExpired` event."""

    e: Optional[str] = None
    E: Optional[int] = None
    listenKey: Optional[str] = None


class ExecutionReport(BaseModel):
    """Spot `executionReport` event."""

    e: Optional[str] = None
    E: Optional[int] = None
    s: Optional[str] = None


class UserDataStreamEventsResponse(BaseModel):
    """Mirrors the generated oneOf wrapper for user data stream events."""

    oneof_schema_1_validator: "Optional[OrderTradeUpdate]" = None
    oneof_schema_2_validator: "Optional[ListenKeyExpired]" = None
    oneof_schema_3_validator: "Optional[ExecutionReport]" = None
    actual_instance: (
        "Optional[Union[OrderTradeUpdate, ListenKeyExpired, ExecutionReport, dict]]"
    ) = None
    one_of_schemas: "Set[str]" = {
        "OrderTradeUpdate",
        "ListenKeyExpired",
        "ExecutionReport",
    }

    model_config = ConfigDict(
        validate_assignment=True,
        protected_namespaces=(),
    )


class AccountUpdate(BaseModel):
    """Generated-style `ACCOUNT_UPDATE` event: no `e` field, extras kept by `from_dict`."""

    E: Optional[StrictInt] = None
    T: Optional[StrictInt] = None
    additional_properties: Dict[str, Any] = {}
    __properties: ClassVar[List[str]] = ["E", "T"]

    @classmethod
    def from_dict(cls, obj: Optional[Dict[str, Any]]) -> "Optional[AccountUpdate]":
        if obj is None:
            return None
        _obj = cls.model_validate({"E": obj.get("E"), "T": obj.get("T")})
        for _key in obj.keys():
            if _key not in cls.__properties:
                _obj.additional_properties[_key] = obj.get(_key)
        return _obj

    def to_dict(self) -> Dict[str, Any]:
        _dict = self.model_dump(
            by_alias=True, exclude={"additional_properties"}, exclude_none=True
        )
        _dict.update(self.additional_properties)
        return _dict


class GeneratedUserDataStreamEventsResponse(BaseModel):
    """Wrapper whose event model is generated-style."""

    oneof_schema_1_validator: "Optional[AccountUpdate]" = None
    actual_instance: "Optional[Union[AccountUpdate, dict]]" = None
    one_of_schemas: "Set[str]" = {"AccountUpdate"}

    model_config = ConfigDict(
        validate_assignment=True,
        protected_namespaces=(),
    )


class TestGetValidatorFieldMap(unittest.TestCase):

    def test_field_map(self):
        field_map = get_validator_field_map(UserResponse)
        self.assertIn(EventA, field_map)
        self.assertIn(EventB, field_map)
        self.assertEqual(field_map[EventA], "oneof_schema_eventa_validator")
        self.assertEqual(field_map[EventB], "oneof_schema_eventb_validator")


class TestNormalizeEventName(unittest.TestCase):

    def test_strips_separators_and_case(self):
        self.assertEqual(normalize_event_name("ORDER_TRADE_UPDATE"), "ordertradeupdate")
        self.assertEqual(normalize_event_name("OrderTradeUpdate"), "ordertradeupdate")
        self.assertEqual(normalize_event_name("listenKeyExpired"), "listenkeyexpired")
        self.assertEqual(normalize_event_name("Listenkeyexpired"), "listenkeyexpired")


class TestResolveModelFromEvent(unittest.TestCase):

    def test_valid_event(self):
        model_cls = resolve_model_from_event(UserResponse, "eventA")
        self.assertIs(model_cls, EventA)

    def test_invalid_event(self):
        model_cls = resolve_model_from_event(UserResponse, "nonexistent")
        self.assertIsNone(model_cls)

    def test_empty_event(self):
        model_cls = resolve_model_from_event(UserResponse, "")
        self.assertIsNone(model_cls)

    def test_screaming_snake_case_event(self):
        model_cls = resolve_model_from_event(
            UserDataStreamEventsResponse, "ORDER_TRADE_UPDATE"
        )
        self.assertIs(model_cls, OrderTradeUpdate)

    def test_camel_case_event(self):
        model_cls = resolve_model_from_event(
            UserDataStreamEventsResponse, "listenKeyExpired"
        )
        self.assertIs(model_cls, ListenKeyExpired)

        model_cls = resolve_model_from_event(
            UserDataStreamEventsResponse, "executionReport"
        )
        self.assertIs(model_cls, ExecutionReport)


class TestParseUserEvent(unittest.TestCase):

    def test_invalid_event(self):
        payload = {"e": "unknown", "data": 123}
        instance = parse_user_event(payload, UserResponse)
        self.assertIsInstance(instance, UserResponse)
        self.assertEqual(instance.actual_instance["data"], 123)

    def test_invalid_payload(self):
        payload = {"e": "eventA", "x": "wrong_type", "y": "hello"}
        instance = parse_user_event(payload, UserResponse)
        self.assertIsInstance(instance, UserResponse)
        self.assertEqual(instance.actual_instance["x"], "wrong_type")

    def test_screaming_snake_case_event_populates_actual_instance(self):
        payload = {"e": "ORDER_TRADE_UPDATE", "E": 1568879465650, "i": 8886774}
        instance = parse_user_event(payload, UserDataStreamEventsResponse)

        self.assertIsInstance(instance.actual_instance, OrderTradeUpdate)
        self.assertEqual(instance.actual_instance.i, 8886774)

    def test_screaming_snake_case_event_populates_validator_field(self):
        payload = {"e": "ORDER_TRADE_UPDATE", "E": 1568879465650, "i": 8886774}
        instance = parse_user_event(payload, UserDataStreamEventsResponse)

        self.assertIsInstance(instance.oneof_schema_1_validator, OrderTradeUpdate)
        self.assertIsNone(instance.oneof_schema_2_validator)
        self.assertIsNone(instance.oneof_schema_3_validator)

    def test_camel_case_event_populates_actual_instance(self):
        payload = {"e": "listenKeyExpired", "E": 1736996475556, "listenKey": "abc"}
        instance = parse_user_event(payload, UserDataStreamEventsResponse)

        self.assertIsInstance(instance.actual_instance, ListenKeyExpired)
        self.assertEqual(instance.actual_instance.listenKey, "abc")

    def test_unknown_event_falls_back_to_raw_payload(self):
        payload = {"e": "SOME_FUTURE_EVENT", "foo": "bar"}
        instance = parse_user_event(payload, UserDataStreamEventsResponse)

        self.assertIsInstance(instance, UserDataStreamEventsResponse)
        self.assertEqual(instance.actual_instance["foo"], "bar")

    def test_missing_event_name_falls_back_to_raw_payload(self):
        payload = {"foo": "bar"}
        instance = parse_user_event(payload, UserDataStreamEventsResponse)

        self.assertIsInstance(instance, UserDataStreamEventsResponse)
        self.assertEqual(instance.actual_instance["foo"], "bar")

    def test_event_type_kept_when_model_does_not_declare_it(self):
        payload = {"e": "ACCOUNT_UPDATE", "E": 1564745798939, "T": 1564745798938}
        instance = parse_user_event(payload, GeneratedUserDataStreamEventsResponse)

        event = instance.actual_instance
        self.assertIsInstance(event, AccountUpdate)
        self.assertIs(instance.oneof_schema_1_validator, event)
        self.assertEqual(event.E, 1564745798939)
        self.assertEqual(event.additional_properties, {"e": "ACCOUNT_UPDATE"})
        self.assertEqual(event.to_dict()["e"], "ACCOUNT_UPDATE")

    def test_generated_model_with_invalid_field_falls_back_to_raw_payload(self):
        payload = {"e": "ACCOUNT_UPDATE", "E": "not-an-int"}
        instance = parse_user_event(payload, GeneratedUserDataStreamEventsResponse)

        self.assertIsInstance(instance, GeneratedUserDataStreamEventsResponse)
        self.assertEqual(instance.actual_instance, payload)


class TestRedactSensitiveInfo(unittest.TestCase):
    def test_redact_simple_dict(self):
        config = {"apiKey": "myapikey", "otherKey": "value"}
        expected = {"apiKey": "[REDACTED]", "otherKey": "value"}
        result = redact_sensitive_info(config)
        self.assertEqual(result, expected)

    def test_redact_nested_dict(self):
        config = {
            "params": {
                "apiKey": "myapikey",
                "nested": {"signature": "mysignature", "keep": "this"},
            },
            "normal": "value",
        }
        expected = {
            "params": {
                "apiKey": "[REDACTED]",
                "nested": {"signature": "[REDACTED]", "keep": "this"},
            },
            "normal": "value",
        }
        result = redact_sensitive_info(config)
        self.assertEqual(result, expected)

    def test_redact_ordereddict(self):
        config = OrderedDict(
            [
                ("apiKey", "keyvalue"),
                (
                    "params",
                    OrderedDict([("signature", "signature"), ("other", "data")]),
                ),
            ]
        )
        expected = OrderedDict(
            [
                ("apiKey", "[REDACTED]"),
                (
                    "params",
                    OrderedDict([("signature", "[REDACTED]"), ("other", "data")]),
                ),
            ]
        )
        result = redact_sensitive_info(config)
        self.assertEqual(result, expected)

    def test_redact_list_of_dicts(self):
        config = {"list": [{"apiKey": "key1"}, {"normal": "value"}]}
        expected = {"list": [{"apiKey": "[REDACTED]"}, {"normal": "value"}]}
        result = redact_sensitive_info(config)
        self.assertEqual(result, expected)

    def test_no_sensitive_keys(self):
        config = {"foo": "bar", "baz": [1, 2, 3], "nested": {"a": 1}}
        expected = config.copy()
        result = redact_sensitive_info(config)
        self.assertEqual(result, expected)


class TestRedactConfiguration(unittest.TestCase):
    SECRETS = {
        "api_secret": "super-secret",
        "private_key": "a-private-key",
        "private_key_passphrase": "letmein",
    }

    def test_redacts_every_rest_credential(self):
        config = ConfigurationRestAPI(api_key="my-api-key", **self.SECRETS)

        redacted = redact_configuration(config)

        self.assertEqual(redacted["api_key"], "[REDACTED]")
        for field in self.SECRETS:
            self.assertEqual(redacted[field], "[REDACTED]")
        self.assertNotIn("super-secret", str(redacted))

    def test_redacts_the_api_key_mirrored_into_the_headers(self):
        config = ConfigurationRestAPI(api_key="my-api-key")

        redacted = redact_configuration(config)

        self.assertEqual(redacted["base_headers"]["X-MBX-APIKEY"], "[REDACTED]")
        self.assertEqual(redacted["base_headers"]["Accept"], "application/json")

    def test_redacts_the_proxy_password_only(self):
        config = ConfigurationRestAPI(
            proxy={
                "protocol": "http",
                "host": "proxyserver.com",
                "port": 8080,
                "auth": {"username": "user", "password": "proxy-password"},
            }
        )

        redacted = redact_configuration(config)

        self.assertEqual(redacted["proxy"]["auth"]["password"], "[REDACTED]")
        self.assertEqual(redacted["proxy"]["auth"]["username"], "user")
        self.assertEqual(redacted["proxy"]["host"], "proxyserver.com")

    def test_keeps_a_proxy_without_auth_intact(self):
        proxy = {"protocol": "http", "host": "proxyserver.com", "port": 8080}
        config = ConfigurationRestAPI(proxy=proxy)

        self.assertEqual(redact_configuration(config)["proxy"], proxy)

    def test_keeps_non_sensitive_fields_readable(self):
        config = ConfigurationRestAPI(base_path="https://api.binance.com", retries=5)

        redacted = redact_configuration(config)

        self.assertEqual(redacted["base_path"], "https://api.binance.com")
        self.assertEqual(redacted["retries"], 5)

    def test_tells_an_unset_credential_apart_from_a_redacted_one(self):
        redacted = redact_configuration(ConfigurationRestAPI(api_key="my-api-key"))

        self.assertIsNone(redacted["api_secret"])
        self.assertIsNone(redacted["private_key"])
        self.assertEqual(redacted["api_key"], "[REDACTED]")

    def test_does_not_mutate_the_configuration(self):
        config = ConfigurationRestAPI(api_key="my-api-key", **self.SECRETS)

        redact_configuration(config)

        self.assertEqual(config.api_secret, "super-secret")
        self.assertEqual(config.base_headers["X-MBX-APIKEY"], "my-api-key")

    def test_survives_a_configuration_holding_an_ssl_context(self):
        """An `ssl.SSLContext` cannot be deep-copied, so it must be passed through."""
        context = ssl.create_default_context()
        config = ConfigurationRestAPI(api_key="my-api-key", https_agent=context)

        self.assertIs(redact_configuration(config)["https_agent"], context)

    def test_redacts_the_websocket_credentials(self):
        config = ConfigurationWebSocketAPI(api_key="my-api-key", **self.SECRETS)

        redacted = redact_configuration(config)

        self.assertEqual(redacted["api_secret"], "[REDACTED]")
        self.assertEqual(redacted["stream_url"], None)

    def test_redacts_a_ws_token_added_by_a_subclass(self):
        config = ConfigurationWebSocketStreams()
        config.ws_token = "a-token"

        self.assertEqual(redact_configuration(config)["ws_token"], "[REDACTED]")

    def test_accepts_a_plain_dict_too(self):
        redacted = redact_configuration({"api_secret": "s", "retries": 3})

        self.assertEqual(redacted, {"api_secret": "[REDACTED]", "retries": 3})


class TestRedactedRepr(unittest.TestCase):
    SECRETS = {
        "api_secret": "super-secret",
        "private_key": "a-private-key",
        "private_key_passphrase": "letmein",
    }

    def test_printing_a_rest_configuration_leaks_nothing(self):
        config = ConfigurationRestAPI(api_key="my-api-key", **self.SECRETS)

        rendered = repr(config)

        self.assertNotIn("my-api-key", rendered)
        for secret in self.SECRETS.values():
            self.assertNotIn(secret, rendered)
        self.assertIn("api_secret='[REDACTED]'", rendered)

    def test_names_the_configuration_class(self):
        self.assertTrue(
            repr(ConfigurationRestAPI()).startswith("ConfigurationRestAPI(")
        )

    def test_str_is_redacted_too(self):
        config = ConfigurationWebSocketAPI(api_key="my-api-key", **self.SECRETS)

        self.assertNotIn("super-secret", str(config))
        self.assertEqual(str(config), repr(config))

    def test_keeps_non_sensitive_fields_readable(self):
        config = ConfigurationRestAPI(base_path="https://api.binance.com", retries=5)

        rendered = repr(config)

        self.assertIn("base_path='https://api.binance.com'", rendered)
        self.assertIn("retries=5", rendered)

    def test_redacts_the_streams_configuration(self):
        config = ConfigurationWebSocketStreams(
            proxy={
                "protocol": "http",
                "host": "proxyserver.com",
                "port": 8080,
                "auth": {"username": "user", "password": "proxy-password"},
            }
        )

        rendered = repr(config)

        self.assertNotIn("proxy-password", rendered)
        self.assertIn("proxyserver.com", rendered)

    def test_renders_a_configuration_holding_an_ssl_context(self):
        config = ConfigurationRestAPI(https_agent=ssl.create_default_context())

        self.assertIn("https_agent=", repr(config))


class TestRedactedAttributes(unittest.TestCase):
    """`vars()` and `__dict__` read the attributes instead of formatting the object."""

    SECRETS = {
        "api_secret": "super-secret",
        "private_key": "a-private-key",
        "private_key_passphrase": "letmein",
    }

    def setUp(self):
        self.config = ConfigurationRestAPI(api_key="my-api-key", **self.SECRETS)

    def test_vars_is_redacted(self):
        attributes = vars(self.config)

        self.assertEqual(attributes["api_key"], "[REDACTED]")
        self.assertEqual(attributes["api_secret"], "[REDACTED]")
        self.assertEqual(attributes["base_headers"]["X-MBX-APIKEY"], "[REDACTED]")
        self.assertEqual(attributes["base_path"], None)

    def test_dunder_dict_is_redacted(self):
        self.assertEqual(self.config.__dict__, vars(self.config))

    def test_serializing_vars_leaks_nothing(self):
        dumped = json.dumps(vars(self.config))

        self.assertIn("timeout", dumped)
        self.assertNotIn("my-api-key", dumped)
        for secret in self.SECRETS.values():
            self.assertNotIn(secret, dumped)

    def test_reading_an_attribute_still_returns_the_real_credential(self):
        self.assertEqual(self.config.api_key, "my-api-key")
        self.assertEqual(self.config.api_secret, "super-secret")
        self.assertEqual(self.config.base_headers["X-MBX-APIKEY"], "my-api-key")

    def test_writing_an_attribute_still_works(self):
        self.config.timeout = 42
        self.config.api_key = "another-key"

        self.assertEqual(self.config.timeout, 42)
        self.assertEqual(self.config.api_key, "another-key")
        self.assertEqual(vars(self.config)["timeout"], 42)

    def test_copying_a_configuration_keeps_its_credentials(self):
        self.assertEqual(copy.copy(self.config).api_key, "my-api-key")
        self.assertEqual(copy.deepcopy(self.config).api_secret, "super-secret")
        self.assertEqual(pickle.loads(pickle.dumps(self.config)).api_key, "my-api-key")

    def test_the_redacted_dict_is_a_copy(self):
        vars(self.config)["api_key"] = "written-through"

        self.assertEqual(self.config.api_key, "my-api-key")


class TestResolveHttpsAgent(unittest.TestCase):
    def test_none_resolves_to_the_verified_default(self):
        with warnings.catch_warnings(record=True) as captured:
            warnings.simplefilter("always")
            self.assertIs(resolve_https_agent(None), True)

        self.assertEqual(captured, [])

    def test_true_is_passed_through_without_warning(self):
        with warnings.catch_warnings(record=True) as captured:
            warnings.simplefilter("always")
            self.assertIs(resolve_https_agent(True), True)

        self.assertEqual(captured, [])

    def test_an_ssl_context_is_passed_through_without_warning(self):
        context = ssl.create_default_context()

        with warnings.catch_warnings(record=True) as captured:
            warnings.simplefilter("always")
            self.assertIs(resolve_https_agent(context), context)

        self.assertEqual(captured, [])

    def test_false_warns_but_is_honoured(self):
        with self.assertWarns(UserWarning) as captured:
            resolved = resolve_https_agent(False)

        self.assertIs(resolved, False)
        self.assertIn("disables TLS certificate verification", str(captured.warning))


class TestStripStrictTypes(unittest.TestCase):
    def test_strips_strict_from_scalars(self):
        self.assertIs(strip_strict_types(StrictStr), str)
        self.assertIs(strip_strict_types(StrictInt), int)

    def test_strips_strict_inside_containers(self):
        self.assertEqual(strip_strict_types(Optional[StrictStr]), Optional[str])
        self.assertEqual(strip_strict_types(List[StrictInt]), list[int])
        self.assertEqual(
            strip_strict_types(Optional[List[StrictStr]]), Optional[list[str]]
        )

    def test_keeps_other_metadata_and_plain_annotations(self):
        self.assertEqual(
            strip_strict_types(Annotated[StrictStr, "note"]), Annotated[str, "note"]
        )
        self.assertIs(strip_strict_types(str), str)
        self.assertEqual(strip_strict_types(Optional[str]), Optional[str])

    def test_keeps_strict_on_every_other_scalar(self):
        self.assertIs(strip_strict_types(StrictBool), StrictBool)
        self.assertIs(strip_strict_types(StrictFloat), StrictFloat)
        self.assertEqual(
            strip_strict_types(Optional[StrictFloat]), Optional[StrictFloat]
        )
        self.assertEqual(strip_strict_types(List[StrictBool]), list[StrictBool])


class RelaxRowModel(BaseModel):
    model_config = ConfigDict(populate_by_name=True, validate_assignment=True)

    duration: Optional[StrictStr] = None
    accrual_days: Optional[StrictStr] = Field(default=None, alias="accrualDays")


class RelaxResponseModel(BaseModel):
    model_config = ConfigDict(populate_by_name=True, validate_assignment=True)

    position_id: Optional[StrictStr] = Field(default=None, alias="positionId")
    purchase_id: Optional[StrictInt] = Field(default=None, alias="purchaseId")
    rows: Optional[List[RelaxRowModel]] = None

    @classmethod
    def from_dict(cls, obj):
        return cls.model_validate(obj)


class OtherScalarsModel(BaseModel):
    model_config = ConfigDict(populate_by_name=True, validate_assignment=True)

    locked: Optional[StrictBool] = None
    apr: Optional[StrictFloat] = None
    # A bare field, whose `Strict()` pydantic keeps on the field rather than in the annotation.
    enabled: StrictBool = False


class FloatIntoStringModel(BaseModel):
    """A dedicated model, because relaxing one patches it in place for the whole process."""

    model_config = ConfigDict(populate_by_name=True, validate_assignment=True)

    apr: Optional[StrictStr] = None
    quantity: Optional[StrictStr] = None


class TestRelaxModelStrictness(unittest.TestCase):
    def test_relaxes_nested_models_and_coerces_to_declared_types(self):
        payload = {
            "positionId": 12345,
            "purchaseId": 40607,
            "rows": [{"duration": 60, "accrualDays": 4}],
        }

        with self.assertRaises(ValidationError):
            RelaxResponseModel.model_validate(payload)

        relax_model_strictness(RelaxResponseModel)
        parsed = RelaxResponseModel.model_validate(payload)

        self.assertEqual(parsed.position_id, "12345")
        self.assertEqual(parsed.purchase_id, 40607)
        self.assertEqual(parsed.rows[0].duration, "60")
        self.assertEqual(parsed.rows[0].accrual_days, "4")

    def test_still_accepts_the_declared_types(self):
        relax_model_strictness(RelaxResponseModel)
        parsed = RelaxResponseModel.model_validate(
            {"positionId": "12345", "rows": [{"duration": "60"}]}
        )

        self.assertEqual(parsed.position_id, "12345")
        self.assertEqual(parsed.rows[0].duration, "60")

    def test_ignores_non_models(self):
        relax_model_strictness(None)
        relax_model_strictness(dict)

    def test_a_number_sent_for_a_string_is_coerced_whatever_its_json_type(self):
        relax_model_strictness(FloatIntoStringModel)
        parsed = FloatIntoStringModel.model_validate({"apr": 12.5, "quantity": 3})

        self.assertEqual(parsed.apr, "12.5")
        self.assertEqual(parsed.quantity, "3")

    def test_every_other_scalar_stays_strict(self):
        relax_model_strictness(OtherScalarsModel)

        with self.assertRaises(ValidationError):
            OtherScalarsModel.model_validate({"locked": 1})

        with self.assertRaises(ValidationError):
            OtherScalarsModel.model_validate({"apr": "1.5"})

        with self.assertRaises(ValidationError):
            OtherScalarsModel.model_validate({"enabled": 1})

        parsed = OtherScalarsModel.model_validate(
            {"locked": True, "apr": 1.5, "enabled": True}
        )

        self.assertIs(parsed.locked, True)
        self.assertEqual(parsed.apr, 1.5)
        self.assertIs(parsed.enabled, True)


class StrictOnlyResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    position_id: Optional[StrictStr] = Field(default=None, alias="positionId")

    @classmethod
    def from_dict(cls, obj):
        return cls.model_validate(obj)


class NestedStrictResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    position_id: Optional[StrictInt] = Field(default=None, alias="positionId")
    nested: Optional[RelaxRowModel] = None

    @classmethod
    def from_dict(cls, obj):
        return cls.model_validate(obj)


class UnparsableResponse(BaseModel):
    position_id: Optional[StrictStr] = None
    nested: Optional[RelaxRowModel] = None

    @classmethod
    def from_dict(cls, obj):
        return cls.model_validate(obj)


class TestSendRequestResponseValidation(unittest.TestCase):
    def setUp(self):
        self.session = Mock(spec=requests.Session)
        self.configuration = ConfigurationRestAPI(base_path="https://api.test.com")

    def _respond(self, payload):
        mock_response = Mock(status_code=200, headers={})
        mock_response.json.return_value = payload
        mock_response.text = json.dumps(payload)
        self.session.request.return_value = mock_response

    @patch("binance_common.utils.parse_rate_limit_headers", return_value=[])
    def test_numeric_scalar_is_parsed_into_the_model(self, mock_parse_rate_limits):
        self._respond({"positionId": 12345})

        with self.assertLogs(level="WARNING") as logs:
            response = send_request(
                self.session,
                self.configuration,
                "GET",
                "/test",
                response_model=StrictOnlyResponse,
            )

        data = response.data()
        self.assertIsInstance(data, StrictOnlyResponse)
        self.assertEqual(data.position_id, "12345")
        self.assertIn("strict typing removed", logs.output[0])

    @patch("binance_common.utils.parse_rate_limit_headers", return_value=[])
    def test_nested_numeric_scalars_are_parsed_into_the_model(
        self, mock_parse_rate_limits
    ):
        self._respond({"positionId": 1, "nested": {"duration": 60, "accrualDays": 4}})

        response = send_request(
            self.session,
            self.configuration,
            "GET",
            "/test",
            response_model=NestedStrictResponse,
        )

        data = response.data()
        self.assertIsInstance(data, NestedStrictResponse)
        self.assertEqual(data.nested.duration, "60")
        self.assertEqual(data.nested.accrual_days, "4")

    def test_there_is_no_configuration_toggle_to_opt_out(self):
        self.assertFalse(hasattr(self.configuration, "relax_response_validation"))

        with self.assertRaises(TypeError):
            ConfigurationRestAPI(
                base_path="https://api.test.com", relax_response_validation=False
            )

    @patch("binance_common.utils.parse_rate_limit_headers", return_value=[])
    def test_unparsable_payload_still_falls_back_to_the_raw_payload(
        self, mock_parse_rate_limits
    ):
        payload = {"positionId": "1", "nested": ["not", "an", "object"]}
        self._respond(payload)

        with self.assertLogs(level="WARNING") as logs:
            response = send_request(
                self.session,
                self.configuration,
                "GET",
                "/test",
                response_model=UnparsableResponse,
            )

        self.assertEqual(response.data(), payload)
        self.assertIn("Returning the raw payload", logs.output[0])


class TestMountHttpsAgent(unittest.TestCase):
    def test_mounts_the_adapter_once_per_agent(self):
        session = requests.Session()
        context = ssl.create_default_context()

        mount_https_agent(session, context)
        adapter = session.adapters["https://"]
        mount_https_agent(session, context)

        self.assertIs(session.adapters["https://"], adapter)
        self.assertIs(session.adapters["http://"], adapter)
        self.assertIs(adapter.ssl_context, context)

    def test_replaces_the_adapter_when_the_agent_changes(self):
        session = requests.Session()
        first = ssl.create_default_context()
        second = ssl.create_default_context()

        mount_https_agent(session, first)
        old_adapter = session.adapters["https://"]
        with patch.object(old_adapter, "close") as close:
            mount_https_agent(session, second)

        self.assertIsNot(session.adapters["https://"], old_adapter)
        self.assertIs(session.adapters["https://"].ssl_context, second)
        close.assert_called_once()

    def test_send_request_keeps_the_same_adapter(self):
        session = requests.Session()
        configuration = ConfigurationRestAPI(
            api_key="key",
            api_secret="secret",
            base_path="https://api.example.com",
            https_agent=ssl.create_default_context(),
        )
        response = Mock(status_code=200, headers={})
        response.json.return_value = {}
        response.text = "{}"

        adapters = []
        with patch.object(session, "request", return_value=response):
            for _ in range(3):
                send_request(session, configuration, "GET", "/api/v3/ping")
                adapters.append(session.adapters["https://"])

        self.assertEqual(len({id(adapter) for adapter in adapters}), 1)


if __name__ == "__main__":
    unittest.main()
