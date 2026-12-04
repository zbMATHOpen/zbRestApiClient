from typing import Optional

import pytest

from zbmath_client.limiter import TokenBucketLimiter


@pytest.mark.parametrize("rate", [0.5, 1.0, 2.0])
def test_fixed_capacity_spaces_calls_after_idle(
    fake_clock, rate: float,
) -> None:
    limiter = TokenBucketLimiter(rate)
    limiter.wait()
    assert fake_clock.sleeps == []

    limiter.wait()
    assert fake_clock.sleeps == [1.0 / rate]

    fake_clock.now += 10.0
    limiter.wait()
    assert fake_clock.sleeps == [1.0 / rate]
    limiter.wait()
    assert fake_clock.sleeps == [1.0 / rate] * 2


@pytest.mark.parametrize(
    "rate", [None, 0.0, -1.0, float("nan")],
)
def test_invalid_rates_are_rejected(rate: Optional[float]) -> None:
    with pytest.raises(ValueError):
        TokenBucketLimiter(rate)


def test_elapsed_request_time_reduces_wait(fake_clock) -> None:
    limiter = TokenBucketLimiter(1.0)
    limiter.wait()
    fake_clock.now += 0.25
    limiter.wait()
    assert fake_clock.sleeps == [0.75]
