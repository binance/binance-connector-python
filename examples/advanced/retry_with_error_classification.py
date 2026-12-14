"""Example: classify SDK failures and retry only the transient ones.

Root cause of brittle trading/replay scripts: ``try/except Exception`` around a
client call treats a 4xx (bad symbol, bad signature) the same as a timeout or a
429 rate limit. Retrying the former wastes the rate-limit budget, while giving up
on the latter silently drops data.

This example puts a small classifier between the SDK call and the retry loop, so
failure attribution is explicit and the backoff is capped. Standard library only.

Run:
    pip install binance-connector
    python examples/advanced/retry_with_error_classification.py
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from enum import Enum
from typing import Callable, TypeVar

T = TypeVar("T")


class FailureKind(str, Enum):
    TRANSIENT = "transient"   # timeout, connection reset, 429, 5xx
    PERMANENT = "permanent"   # 4xx: bad request, auth, invalid symbol
    UNKNOWN = "unknown"       # no status information available


@dataclass(frozen=True)
class Failure:
    kind: FailureKind
    reason: str
    status: int | None = None

    @property
    def retryable(self) -> bool:
        return self.kind is FailureKind.TRANSIENT


def classify(exc: BaseException) -> Failure:
    """Best-effort classification that works across connector error classes."""
    status = getattr(exc, "status_code", None)
    if status is None:
        status = getattr(getattr(exc, "response", None), "status_code", None)
    name = type(exc).__name__.lower()
    reason = str(exc)[:300]

    if status is not None:
        try:
            code = int(status)
        except (TypeError, ValueError):
            code = 0
        if code == 429 or code >= 500:
            return Failure(FailureKind.TRANSIENT, reason, code)
        if 400 <= code < 500:
            return Failure(FailureKind.PERMANENT, reason, code)
    if any(word in name for word in ("timeout", "connection", "network", "ratelimit")):
        return Failure(FailureKind.TRANSIENT, reason)
    if any(word in name for word in ("invalid", "validation", "signature", "auth")):
        return Failure(FailureKind.PERMANENT, reason)
    return Failure(FailureKind.UNKNOWN, reason)


def with_retry(
    operation: Callable[[], T],
    *,
    max_attempts: int = 4,
    base_delay: float = 0.5,
    max_delay: float = 8.0,
    on_failure: Callable[[Failure, int], None] | None = None,
) -> T:
    """Run operation, retrying only transient failures with capped backoff."""
    for attempt in range(1, max_attempts + 1):
        try:
            return operation()
        except BaseException as exc:
            if isinstance(exc, (KeyboardInterrupt, SystemExit)):
                raise
            failure = classify(exc)
            if on_failure:
                on_failure(failure, attempt)
            if not failure.retryable or attempt == max_attempts:
                raise RuntimeError(
                    f"[{failure.kind.value}] gave up after {attempt} attempt(s): {failure.reason}"
                ) from exc
            time.sleep(min(base_delay * (2 ** (attempt - 1)), max_delay))
    raise AssertionError("unreachable")


def main() -> int:
    from binance.spot import Spot  # imported lazily so the example is inspectable offline

    client = Spot()

    def log(failure: Failure, attempt: int) -> None:
        print(f"[attempt {attempt}] {failure.kind.value}: {failure.reason}")

    ticker = with_retry(lambda: client.ticker_price("BTCUSDT"), on_failure=log)
    print("ticker:", ticker)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
