"""Our own exceptions for HackerRank failures.
The caller of our API sees these messages, so keeping them informative"""


class UpstreamError(Exception):
    """HackerRank could not be reached or did not give a usable response"""


class UpstreamResponseError(UpstreamError):
    """HackerRank responded with data we cannot use"""


class UpstreamStatusError(UpstreamError):
    "HackerRank responded with non 2xx status"

    def __init__(self, status_code: int, what: str = "data") -> None:
        super().__init__(
            f"HackerRank returned an error (HTTP {status_code}) while fetching {what}."
        )
        self.status_code = status_code


class UpstreamTimeoutError(UpstreamError):
    "HackerRank did not respond in time"
