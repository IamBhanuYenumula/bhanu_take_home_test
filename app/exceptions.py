class UpstreamError(Exception):
  """External API could not be reached or did not give a usable response"""

class UpsteamResponseError(UpstreamError):
  """ Invalid Response JSON"""

class UpstreamStatusError(UpstreamError):
  "API responded with non 2xx status"

  def __init__(self, status_code: int) -> None:
    super().__init__(f"Upsteam API returned status {status_code}")
    self.status_code = status_code

class UpstreamTimeoutError(UpstreamError):
  "API respons time out"