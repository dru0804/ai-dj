from urllib.parse import urlparse

import requests

ALLOWED_HOSTS = (".itunes.apple.com", ".mzstatic.com")
MAX_BYTES = 20 * 1024 * 1024


def download_preview(url: str, path: str) -> None:
    """
    Saves an iTunes preview to path.

    The URL comes from the browser, so only Apple's preview hosts are allowed. Otherwise anyone could
    make this server fetch any address, including ones on its own network.
    """
    parsed = urlparse(url)
    if parsed.scheme != "https" or not (parsed.hostname or "").endswith(ALLOWED_HOSTS):
        raise ValueError("Only iTunes preview links can be mixed.")

    with requests.get(url, stream=True, timeout=10, allow_redirects=False) as response:
        if response.status_code != 200:
            raise ValueError("Couldn't download one of the previews. Try another song.")
        size = 0
        with open(path, "wb") as f:
            for chunk in response.iter_content(chunk_size=65536):
                size += len(chunk)
                if size > MAX_BYTES:
                    raise ValueError("That preview is too large.")
                f.write(chunk)
