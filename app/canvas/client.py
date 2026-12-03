"""Canvas reads with bounded pagination and same-origin credential handling."""
from urllib.parse import quote

import httpx


class CanvasClient:
    def __init__(self, base_url: str, token: str, transport=None):
        url = httpx.URL(base_url)
        if url.scheme != "https" or not url.host or url.userinfo or url.query or url.fragment or url.path not in ("", "/"):
            raise ValueError("Canvas base URL must be an HTTPS origin without a path.")
        if not token:
            raise ValueError("Canvas access token is required.")
        self.origin = str(url).rstrip("/")
        self.client = httpx.Client(headers={"Authorization": f"Bearer {token}"}, timeout=30,
                                   follow_redirects=False, transport=transport)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.client.close()

    def get(self, path):
        response = self.client.get(self.origin + "/api/v1/" + path)
        response.raise_for_status()
        return response.json()

    def pages(self, path):
        url = httpx.URL(self.origin + "/api/v1/" + path).copy_merge_params({"per_page": 100})
        origin = httpx.URL(self.origin)
        visited = set()
        for _ in range(1000):
            if (url.scheme, url.host, url.port) != (origin.scheme, origin.host, origin.port) or url.userinfo or not url.path.startswith("/api/v1/"):
                raise ValueError("Unsafe Canvas pagination link.")
            if str(url) in visited:
                raise ValueError("Repeated Canvas pagination link.")
            visited.add(str(url))
            response = self.client.get(url)
            response.raise_for_status()
            rows = response.json()
            if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
                raise ValueError("Expected a Canvas resource list.")
            yield from rows
            next_url = response.links.get("next", {}).get("url")
            if not next_url:
                return
            url = response.url.join(next_url)
        raise ValueError("Canvas pagination limit exceeded.")

    @staticmethod
    def course_path(course_id, resource):
        return f"courses/{quote(str(course_id), safe='')}/{resource}"
