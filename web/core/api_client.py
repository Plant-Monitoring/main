"""Async client for the existing FastAPI backend (API/api.py)."""

from __future__ import annotations

import httpx


class ApiError(Exception):
    pass


class PlantApi:
    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")

    async def _request(self, method: str, path: str, timeout: float, **kwargs) -> dict:
        try:
            async with httpx.AsyncClient(base_url=self.base_url, timeout=timeout) as client:
                r = await client.request(method, path, **kwargs)
        except httpx.HTTPError as ex:
            raise ApiError(f"API not reachable at {self.base_url} ({type(ex).__name__})") from ex
        if r.status_code != 200:
            try:
                detail = r.json().get("detail", r.text)
            except ValueError:
                detail = r.text
            raise ApiError(f"API error {r.status_code}: {str(detail)[:200]}")
        return r.json()

    async def health(self) -> dict:
        return await self._request("GET", "/api/health", timeout=3)

    async def growth(self, payload: dict) -> dict:
        return await self._request("POST", "/growth", timeout=15, json=payload)

    async def detect(self, filename: str, data: bytes, content_type: str | None) -> dict:
        files = {"image": (filename, data, content_type or "application/octet-stream")}
        return await self._request("POST", "/api/detect", timeout=120, files=files)
