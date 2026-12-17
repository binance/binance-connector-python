import os
import logging

from binance_sdk_wallet.wallet import (
    Wallet,
    ConfigurationRestAPI,
    WALLET_REST_API_PROD_URL,
)

# Configure logging
logging.basicConfig(level=logging.INFO)

# Create configuration for the REST API
configuration_rest_api = ConfigurationRestAPI(
    api_key=os.getenv("API_KEY", ""),
    api_secret=os.getenv("API_SECRET", ""),
    base_path=os.getenv("BASE_PATH", WALLET_REST_API_PROD_URL),
)

# Initialize Wallet client
client = Wallet(config_rest_api=configuration_rest_api)


def cancel_withdraw():
    try:
        response = client.rest_api.cancel_withdraw(
            id="b6ae22b3aa844210a7041aee7589627c",
        )

        rate_limits = response.rate_limits
        logging.info(f"cancel_withdraw() rate limits: {rate_limits}")

        data = response.data()
        logging.info(f"cancel_withdraw() response: {data}")
    except Exception as e:
        logging.error(f"cancel_withdraw() error: {e}")


if __name__ == "__main__":
    cancel_withdraw()
