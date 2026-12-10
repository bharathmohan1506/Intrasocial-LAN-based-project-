import socket
import asyncio
import httpx
from typing import Dict, Any, Tuple

API_BASE_URL = "http://127.0.0.1:8000"

def get_lan_ip() -> str:
    """Detects the host machine's active LAN / Hotspot IP address."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except Exception:
        try:
            return socket.gethostbyname(socket.gethostname())
        except Exception:
            return "127.0.0.1"

async def fetch_dashboard_snapshot() -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Concurrently fetches all users and posts from the REST API using Async I/O."""
    async with httpx.AsyncClient(base_url=API_BASE_URL, timeout=5.0) as client:
        users_task = client.get("/api/users")
        posts_task = client.get("/api/posts")
        users_res, posts_res = await asyncio.gather(users_task, posts_task)
        return users_res.json(), posts_res.json()

async def fetch_messages_async(username: str) -> Dict[str, Any]:
    """Asynchronously fetches encrypted messages involving the logged-in user."""
    async with httpx.AsyncClient(base_url=API_BASE_URL, timeout=5.0) as client:
        res = await client.get(f"/api/messages/{username}")
        return res.json()

async def post_json_async(endpoint: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    """Sends an asynchronous POST request to the REST API."""
    async with httpx.AsyncClient(base_url=API_BASE_URL, timeout=5.0) as client:
        res = await client.post(endpoint, json=payload)
        return {"status_code": res.status_code, "data": res.json()}

def run_async(coro):
    """Safely executes an async coroutine from synchronous Streamlit callbacks."""
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None

    if loop and loop.is_running():
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor() as pool:
            return pool.submit(asyncio.run, coro).result()
    return asyncio.run(coro)