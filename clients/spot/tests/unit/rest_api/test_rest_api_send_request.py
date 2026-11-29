import json
import pytest
import requests
from unittest.mock import MagicMock

from binance_common.configuration import ConfigurationRestAPI
from binance_sdk_spot.spot import Spot


class TestRestApiSendRequest:
    @pytest.fixture(autouse=True)
    def setup_client(self):
        self.mock_session = MagicMock(spec=requests.Session)
        config = ConfigurationRestAPI(
            base_path="https://api.binance.com",
            api_key="test-api-key",
            api_secret="test-api-secret",
        )
        self.spot = Spot(config_rest_api=config)
        self.spot.rest_api._session = self.mock_session

    def test_send_request_success(self):
        mock_response = MagicMock(spec=requests.Response)
        mock_response.status_code = 200
        mock_response.text = '{"msg": "pong"}'
        mock_response.json.return_value = {"msg": "pong"}
        mock_response.headers = {"Content-Type": "application/json"}
        self.mock_session.request.return_value = mock_response

        response = self.spot.rest_api.send_request("/api/v3/ping", "GET")
        assert response.status == 200
        assert response.data() == {"msg": "pong"}
        self.mock_session.request.assert_called_once()
        call_kwargs = self.mock_session.request.call_args.kwargs
        assert call_kwargs["method"] == "GET"
        assert "/api/v3/ping" in call_kwargs["url"]

    def test_send_signed_request_success(self):
        mock_response = MagicMock(spec=requests.Response)
        mock_response.status_code = 200
        mock_response.text = '{"makerCommission": 15}'
        mock_response.json.return_value = {"makerCommission": 15}
        mock_response.headers = {"Content-Type": "application/json"}
        self.mock_session.request.return_value = mock_response

        response = self.spot.rest_api.send_signed_request("/api/v3/account", "GET")
        assert response.status == 200
        assert response.data() == {"makerCommission": 15}
        self.mock_session.request.assert_called_once()
        call_kwargs = self.mock_session.request.call_args.kwargs
        assert call_kwargs["method"] == "GET"
        assert "/api/v3/account" in call_kwargs["url"]
        assert "signature=" in call_kwargs["params"]
