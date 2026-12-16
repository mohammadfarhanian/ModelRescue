"""Direct HTTP requests to local model demo services, never through a proxy.

Local test servers use 127.0.0.1 and must not depend on the host's
HTTP_PROXY / HTTPS_PROXY / NO_PROXY configuration.
"""

import urllib.request

_DIRECT_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def open_local(request, timeout=5):
    """Open localhost test or demo HTTP request without environment proxies."""
    return _DIRECT_OPENER.open(request, timeout=timeout)
