# Changelog

## 7.1.0 - 2026-12-07

### Changed (1)

- Updated `binance-common` library to version `4.11.1`

## 7.0.0 - 2026-12-04

### Changed (4)

- Updated `binance-common` library to version `4.11.0`

#### REST API

- Fixed `send_request()` and `send_signed_request()` raising `TypeError: 'function' object is not subscriptable`
- Added descriptions to response fields
  - affected methods:
    - `get_bnsol_rate_history()` (`GET /sapi/v1/sol-staking/sol/history/rateHistory`)
    - `get_bnsol_rewards_history()` (`GET /sapi/v1/sol-staking/sol/history/bnsolRewardsHistory`)
    - `get_boost_rewards_history()` (`GET /sapi/v1/sol-staking/sol/history/boostRewardsHistory`)
    - `get_eth_redemption_history()` (`GET /sapi/v1/eth-staking/eth/history/redemptionHistory`)
    - `get_eth_staking_history()` (`GET /sapi/v1/eth-staking/eth/history/stakingHistory`)
    - `get_on_chain_yields_locked_product_list()` (`GET /sapi/v1/onchain-yields/locked/list`)
    - `get_on_chain_yields_locked_product_position()` (`GET /sapi/v1/onchain-yields/locked/position`)
    - `get_on_chain_yields_locked_redemption_record()` (`GET /sapi/v1/onchain-yields/locked/history/redemptionRecord`)
    - `get_on_chain_yields_locked_subscription_preview()` (`GET /sapi/v1/onchain-yields/locked/subscriptionPreview`)
    - `get_on_chain_yields_locked_subscription_record()` (`GET /sapi/v1/onchain-yields/locked/history/subscriptionRecord`)
    - `get_wbeth_rate_history()` (`GET /sapi/v1/eth-staking/eth/history/rateHistory`)
    - `get_wbeth_rewards_history()` (`GET /sapi/v1/eth-staking/eth/history/wbethRewardsHistory`)
    - `get_wbeth_unwrap_history()` (`GET /sapi/v1/eth-staking/wbeth/history/unwrapHistory`)
    - `get_wbeth_wrap_history()` (`GET /sapi/v1/eth-staking/wbeth/history/wrapHistory`)
    - `subscribe_eth_staking()` (`POST /sapi/v2/eth-staking/eth/stake`)
    - `subscribe_sol_staking()` (`POST /sapi/v1/sol-staking/sol/stake`)
- Added example values to the REST API model fields

## 6.10.0 - 2026-11-17

### Changed (1)

- Updated `binance-common` library to version `4.10.0`

## 6.9.0 - 2026-11-06

### Changed (1)

- Updated `binance-common` library to version `4.9.0`

## 6.8.0 - 2026-10-29

### Changed (3)

- Updated `binance-common` library to version `4.8.0`
- Updated Dependencies
- Added python version `3.15`

### Removed (1)

- Dropped support for Python `3.10` (minimum supported version is now `3.11`)

## 6.7.0 - 2026-10-23

### Changed (2)

- Updated `binance-common` library to version `4.7.0`
- Updated Dependencies

## 6.6.0 - 2026-10-15

### Changed (2)

- Updated `binance-common` library to version `4.6.0`
- Updated Dependencies

## 6.5.0 - 2026-10-06

### Changed (1)

- Updated `binance-common` library to version `4.5.1`

## 6.4.0 - 2026-09-23

### Changed (1)

- Updated `binance-common` library to version `4.5.0`

## 6.3.0 - 2026-09-02

### Changed (2)

- Updated `binance-common` library to version `4.4.0`
- Updated code generation templates.

## 6.2.0 - 2026-08-19

### Changed (1)

- Updated `binance-common` library to version `4.3.0`

## 6.1.0 - 2026-08-07

### Changed (2)

- Updated `binance-common` library to version `4.2.0`
- Updated Dependencies

## 6.0.0 - 2026-07-14

### Changed (7)

- Updated `binance-common` library to version `4.0.3`
- Modified parameter `asset`:
  - enum added: `WBETH`, `BETH`
  - affected methods:
    - `redeem_eth()` (`POST /sapi/v1/eth-staking/eth/redeem`)
- Modified parameter `positionId`:
  - type `integer` → `string`
  - affected methods:
    - `get_on_chain_yields_locked_redemption_record()` (`GET /sapi/v1/onchain-yields/locked/history/redemptionRecord`)
    - `get_on_chain_yields_locked_product_position()` (`GET /sapi/v1/onchain-yields/locked/position`)
- Modified parameter `redeemTo`:
  - enum added: `SPOT`, `FLEXIBLE`
  - affected methods:
    - `set_on_chain_yields_locked_product_redeem_option()` (`POST /sapi/v1/onchain-yields/locked/setRedeemOption`)
- Modified parameter `redeemTo`:
  - enum added: `SPOT`, `FLEXIBLE`
  - affected methods:
    - `subscribe_on_chain_yields_locked_product()` (`POST /sapi/v1/onchain-yields/locked/subscribe`)
- Modified parameter `sourceAccount`:
  - enum added: `SPOT`, `FUND`, `ALL`
  - affected methods:
    - `subscribe_on_chain_yields_locked_product()` (`POST /sapi/v1/onchain-yields/locked/subscribe`)
- Modified parameter `type`:
  - enum added: `CLAIM`, `DISTRIBUTE`
  - affected methods:
    - `get_boost_rewards_history()` (`GET /sapi/v1/sol-staking/sol/history/boostRewardsHistory`)

## 5.11.0 - 2026-06-09

### Changed (2)

- Updated `binance-common` library to version `4.0.0`
- Updated `pyproject.toml` dependencies

## 5.10.0 - 2026-05-29

### Changed (1)

- Updated `binance-common` library to version `3.10.0`

## 5.9.0 - 2026-05-22

- Updated `binance-common` library to version `3.9.2`
- Updated `pyproject.toml` dependencies

## 5.8.0 - 2026-04-29

- Updated `binance-common` library to version `3.9.1`
- Updated `pyproject.toml` dependencies

## 5.7.0 - 2026-04-29

### Changed (1)

- Updated `binance-common` library to version `3.9.0`

## 5.6.0 - 2026-03-26

### Changed (8)

- Updated `binance-common` library to version `3.8.0`
- Updated `tox` file
- - Added parameter `purchaseId`
  - affected methods:
    - `get_eth_staking_history()` (`GET /sapi/v1/eth-staking/eth/history/stakingHistory`)
    - `get_sol_staking_history()` (`GET /sapi/v1/sol-staking/sol/history/stakingHistory`)
- Added parameter `redeemId`
  - affected methods:
    - `get_eth_redemption_history()` (`GET /sapi/v1/eth-staking/eth/history/redemptionHistory`)
    - `get_sol_redemption_history()` (`GET /sapi/v1/sol-staking/sol/history/redemptionHistory`)
- Modified response for `redeem_eth()` (`POST /sapi/v1/eth-staking/eth/redeem`):
  - property `redeemId` added

- Modified response for `redeem_sol()` (`POST /sapi/v1/sol-staking/sol/redeem`):
  - property `redeemId` added

- Modified response for `subscribe_sol_staking()` (`POST /sapi/v1/sol-staking/sol/stake`):
  - property `purchaseId` added

- Modified response for `subscribe_eth_staking()` (`POST /sapi/v2/eth-staking/eth/stake`):
  - property `purchaseId` added

## 5.5.0 - 2026-03-16

### Changed (1)

- Updated `binance-common` library to version `3.7.0`

## 5.4.0 - 2026-02-11

### Changed (2)

- Updated `binance-common` library to version `3.6.0`
- Updated `pyproject.toml` dependencies

## 5.3.0 - 2026-01-29

### Changed (1)

- Updated `binance-common` library to version `3.5.0`

## 5.2.0 - 2026-01-23

### Changed (1)

- Updated `binance-common` library to version `3.4.1`

## 5.1.0 - 2025-01-13

### Changed (1)

- Updated `binance-common` library to version `3.4.0`

## 5.0.0 - 2025-12-22

- Updated `binance-common` library to version `3.3.0`
- Add `Body` to Rest API request

## 4.0.0 - 2025-11-14

### Changed (1)

- Modified response for `get_current_eth_staking_quota()` (`GET /sapi/v1/eth-staking/eth/quota`):
  - property `redeemPeriod` added
  - property `redeemable` added
  - property `calculating` added
  - property `minRedeemAmount` added
  - property `stakeable` added
  - property `commissionFee` added
  - property `minStakeAmount` added

## 3.2.0 - 2025-10-10

### Changed (2)

- Updated `binance-common` library to version `3.2.0`

#### REST API

- Fixed responses typo

## 3.1.0 - 2025-09-16

### Changed (1)

- Updated `binance-common` library to version `3.1.1`

## 3.0.0 - 2025-09-12

### Added (4)

- `get_soft_staking_product_list()` (`GET /sapi/v1/soft-staking/list`)
- `get_soft_staking_rewards_history()` (`GET /sapi/v1/soft-staking/history/rewardsRecord`)
- `set_soft_staking()` (`GET /sapi/v1/soft-staking/set`)
- Updated `binance-common` library to version `3.1.0`

## 2.1.0 - 2025-09-05

### Changed (1)

- Updated `binance-common` library to version `3.0.0`

## 2.0.0 - 2025-08-22

### Changed (2)

- Standardized type hints for required parameters by replacing `default = None` annotations with `Union[..., None]`

- Modified response for `get_on_chain_yields_locked_product_list()` method (`GET /sapi/v1/onchain-yields/locked/list`):
  - `rows`.`detail`.`subscriptionStartTime`: type `string` → `integer`

## 1.2.0 - 2025-08-07

### Changed (1)

- Updated `binance-common` library to version `1.2.0`

## 1.1.0 - 2025-08-06

### Changed (2)

- Updated `binance-common` library to version `1.1.0`
- Added python version `3.13`

## 1.0.0 - 2025-07-17

- Initial release
