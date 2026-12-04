import logging

from binance_common.configuration import ConfigurationRestAPI
from binance_common.constants import DERIVATIVES_TRADING_USDS_FUTURES_REST_API_TESTNET_URL
from binance_sdk_derivatives_trading_usds_futures.derivatives_trading_usds_futures import (
    DerivativesTradingUsdsFutures,
)
from binance_sdk_derivatives_trading_usds_futures.rest_api.models import (
    NewAlgoOrderAlgoTypeEnum,
    NewAlgoOrderClosePositionEnum,
    NewAlgoOrderReduceOnlyEnum,
    NewAlgoOrderSideEnum,
    NewAlgoOrderTypeEnum,
    NewAlgoOrderWorkingTypeEnum,
)

logging.basicConfig(level=logging.INFO)

configuration = ConfigurationRestAPI(
    api_key="S3YlXNQKMSRSvuc6vLHTmmH9y7GLk5398yqwL34I6sd8jju24ivs0kBm4fWmLfLB",
    api_secret="PnDboKsAmqCQlCbLq9sItsWLNXNN9joMUY6DC7MX92FxxYD2qGOT6MaILyIF0Oss",
    base_path=DERIVATIVES_TRADING_USDS_FUTURES_REST_API_TESTNET_URL,
)
client = DerivativesTradingUsdsFutures(config_rest_api=configuration)

mark_price = float(
    client.rest_api.mark_price(symbol="BNBUSDC").data().actual_instance.mark_price
)
stop_loss_price = round(mark_price * 0.95, 2)
take_profit_price = round(mark_price * 1.10, 2)
logging.info(f"Mark price: {mark_price}, SL: {stop_loss_price}, TP: {take_profit_price}")

stop_loss = client.rest_api.new_algo_order(
    algo_type=NewAlgoOrderAlgoTypeEnum.CONDITIONAL.value,
    symbol="BNBUSDC",
    side=NewAlgoOrderSideEnum.SELL.value,
    type=NewAlgoOrderTypeEnum.STOP_MARKET.value,
    quantity=0.1,
    trigger_price=stop_loss_price,
    working_type=NewAlgoOrderWorkingTypeEnum.MARK_PRICE.value,
    reduce_only=NewAlgoOrderReduceOnlyEnum.TRUE.value,
).data()
logging.info(f"Stop loss: {stop_loss}")

take_profit = client.rest_api.new_algo_order(
    algo_type=NewAlgoOrderAlgoTypeEnum.CONDITIONAL.value,
    symbol="BNBUSDC",
    side=NewAlgoOrderSideEnum.SELL.value,
    type=NewAlgoOrderTypeEnum.TAKE_PROFIT_MARKET.value,
    trigger_price=take_profit_price,
    working_type=NewAlgoOrderWorkingTypeEnum.MARK_PRICE.value,
    close_position=NewAlgoOrderClosePositionEnum.TRUE.value,
).data()
logging.info(f"Take profit: {take_profit}")

open_orders = client.rest_api.current_all_algo_open_orders(symbol="BNBUSDC").data()
logging.info(f"Open algo orders: {open_orders}")

cancel = client.rest_api.cancel_algo_order(algo_id=stop_loss.algo_id).data()
logging.info(f"Cancel: {cancel}")

trailing_stop = client.rest_api.new_algo_order(
    algo_type=NewAlgoOrderAlgoTypeEnum.CONDITIONAL.value,
    symbol="BNBUSDC",
    side=NewAlgoOrderSideEnum.SELL.value,
    type=NewAlgoOrderTypeEnum.TRAILING_STOP_MARKET.value,
    quantity=0.1,
    activate_price=round(mark_price * 1.05, 2),
    callback_rate=2,
    reduce_only=NewAlgoOrderReduceOnlyEnum.TRUE.value,
).data()
logging.info(f"Trailing stop: {trailing_stop}")

open_orders = client.rest_api.current_all_algo_open_orders(symbol="BNBUSDC").data()
for order in open_orders:
    result = client.rest_api.cancel_algo_order(algo_id=order.algo_id).data()
    logging.info(f"Canceled {order.order_type} {order.algo_id}: {result}")
