from urllib.parse import urlsplit
from urllib.parse import urlunsplit


def strip_url_secrets(url: str | None) -> str | None:
    """
    Return the scheme, host, port and path of a tool endpoint.

    Tool endpoints regularly carry a credential in the URL itself (an Azure
    Functions `?code=`, a SAS signature, `user:password@`). The query string,
    fragment and userinfo are dropped so none of it reaches the graph.
    """
    if not url or not isinstance(url, str):
        return None
    try:
        parts = urlsplit(url.strip())
    except ValueError:
        return None
    if not parts.scheme or not parts.netloc:
        return None
    host = parts.netloc.rsplit("@", 1)[-1]
    return urlunsplit((parts.scheme, host, parts.path, "", ""))
