from threading import Lock
from time import monotonic, sleep


class TokenBucketLimiter:
    """
    A token bucket limiter with a fixed capacity of one token.

    The first call is admitted immediately. Further calls require one token,
    replenished at requests_per_second. Idle time cannot accumulate bursts.

    We use a fixed capacity of 1 token so that there are no bursts.
    """

    def __init__(self, requests_per_second: float) -> None:
        if requests_per_second is None or not requests_per_second > 0:
            raise ValueError("requests_per_second must be a positive number.")

        self.requests_per_second = requests_per_second
        self.capacity = 1.0  # we fix a capacity of 1 token
        self.tokens = 1.0
        self.last_request = monotonic()
        self._lock = Lock()

    def wait(self) -> None:
        """Wait until the next request gets a token."""
        with self._lock:
            while True:
                now = monotonic()

                # number of 'tokens' gained since last check
                elapsed = now - self.last_request
                self.last_request = now
                self.tokens += elapsed * self.requests_per_second

                # the number of tokens in the bucket is limited by its capacity
                self.tokens = min(self.tokens, self.capacity)

                # check if we have a token left
                if self.tokens >= 1.0:
                    self.tokens -= 1.0
                    return  # request granted

                # no token left, calculate how long we need to wait
                missing_tokens = 1.0 - self.tokens
                sleep_time = missing_tokens / self.requests_per_second
                sleep(sleep_time)
