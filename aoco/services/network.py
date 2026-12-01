from typing import Any

import requests


class NetworkService:
    @staticmethod
    def get(url: str, data: Any = None, cookies: Any = None, as_json: bool = True):
        try:
            response = requests.get(url, data=data, cookies=cookies, timeout=30)
            response.raise_for_status()
        except requests.RequestException as exc:
            raise RuntimeError(f"Could not download Advent of Code input: {exc}") from exc
        if not as_json and ("text/html" in response.headers.get("Content-Type", "").lower()
                            or response.text.startswith("Please log in")):
            raise RuntimeError("Advent of Code returned a login page; check your session token.")
        return response.json() if as_json else response.text
