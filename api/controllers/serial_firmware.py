"""
Firmware proxy controller for WebSerial and local flashing.
Proxies official WLED releases and binaries from GitHub to bypass browser CORS restrictions and rate limits.
"""
from fastapi import APIRouter, HTTPException, Query, Response
import httpx
import logging
import time
from typing import Any, Dict, List, Optional
import os

router = APIRouter()
logger = logging.getLogger(__name__)

# In-memory release cache
_releases_cache: Dict[str, Any] = {
    "timestamp": 0.0,
    "data": []
}
CACHE_TTL_SECONDS = 900  # 15 minutes
ALLOWED_URL_PREFIX = "https://github.com/Aircoookie/WLED/releases/download/"


@router.get("/firmware/releases", summary="Get official WLED releases")
async def get_official_releases():
    """
    Fetch official WLED releases from GitHub API with caching to prevent rate-limiting.
    """
    now = time.time()
    if _releases_cache["data"] and (now - _releases_cache["timestamp"] < CACHE_TTL_SECONDS):
        return _releases_cache["data"]

    headers = {
        "User-Agent": "WLED-Manager/1.0",
        "Accept": "application/vnd.github.v3+json"
    }

    try:
        async with httpx.AsyncClient(follow_redirects=True, timeout=15.0) as client:
            resp = await client.get(
                "https://api.github.com/repos/Aircoookie/WLED/releases?per_page=15",
                headers=headers
            )
            if resp.status_code == 200:
                releases = resp.json()
                _releases_cache["data"] = releases
                _releases_cache["timestamp"] = now
                return releases
            elif _releases_cache["data"]:
                logger.warning(f"GitHub API returned {resp.status_code}, serving stale cache")
                return _releases_cache["data"]
            else:
                raise HTTPException(
                    status_code=resp.status_code,
                    detail=f"Failed to fetch releases from GitHub: {resp.text}"
                )
    except httpx.RequestError as exc:
        if _releases_cache["data"]:
            logger.warning(f"Network error fetching releases ({exc}), serving stale cache")
            return _releases_cache["data"]
        logger.error(f"Error fetching releases from GitHub: {exc}")
        raise HTTPException(status_code=502, detail=f"Error connecting to GitHub: {str(exc)}")


@router.get("/firmware/download", summary="Proxy official WLED firmware binary")
async def download_firmware_binary(url: str = Query(..., description="GitHub release download URL")):
    """
    Proxies WLED binary downloads to avoid browser CORS issues with GitHub asset storage redirects.
    """
    if not url.startswith(ALLOWED_URL_PREFIX):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid download URL. URL must start with '{ALLOWED_URL_PREFIX}'"
        )

    filename = os.path.basename(url.split("?")[0]) or "firmware.bin"

    headers = {
        "User-Agent": "WLED-Manager/1.0",
        "Accept": "application/octet-stream"
    }

    try:
        async with httpx.AsyncClient(follow_redirects=True, timeout=90.0) as client:
            resp = await client.get(url, headers=headers)
            if resp.status_code != 200:
                raise HTTPException(
                    status_code=resp.status_code,
                    detail=f"Failed to download firmware binary: HTTP {resp.status_code}"
                )
            
            return Response(
                content=resp.content,
                media_type="application/octet-stream",
                headers={
                    "Content-Disposition": f'attachment; filename="{filename}"',
                    "Content-Length": str(len(resp.content)),
                    "Cache-Control": "public, max-age=86400"
                }
            )
    except httpx.RequestError as exc:
        logger.error(f"Error downloading firmware binary from {url}: {exc}")
        raise HTTPException(status_code=502, detail=f"Failed to retrieve binary: {str(exc)}")

