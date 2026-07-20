import asyncio
from collections.abc import Awaitable, Callable


def is_transient(exc: Exception) -> bool:
    status_code = getattr(exc, "status_code", None)
    return (
        isinstance(exc, (TimeoutError, asyncio.TimeoutError))
        or status_code == 429
        or (isinstance(status_code, int) and status_code >= 500)
    )


async def retry_async[ResultT](
    operation: Callable[[], Awaitable[ResultT]],
    *,
    max_retries: int,
) -> ResultT:
    for attempt in range(max_retries + 1):
        try:
            return await operation()
        except Exception as exc:
            if attempt >= max_retries or not is_transient(exc):
                raise
            await asyncio.sleep(min(0.25 * (2**attempt), 1.0))
    raise RuntimeError("unreachable retry state")
