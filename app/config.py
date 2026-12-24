"""Settings: the HackerRank API address, timeouts and limits."""

API_BASE_URL = "https://jsonmock.hackerrank.com/api"
API_TIMEOUT = 10
AUTHOR_MAX_LENGTH = 50  # characters; Hacker author name length
AUTHOR_PATTERN = r"^[A-Za-z0-9_-]+$"  # the characters Hacker News usernames use
REQUEST_TIME_LIMIT = 60.0  # seconds, for all pages
MAX_PAGES = 250
RETRY_DELAY = 0.5
MAX_ATTEMPTS = 3
