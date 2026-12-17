import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout

from practice_order_status import get_order_status


def slow_get_order_status(order_id, delay=0):
    time.sleep(delay)  # pretend the API is slow
    return get_order_status(order_id)


def call_with_timeout(func, timeout_seconds, *args, **kwargs):
    executor = ThreadPoolExecutor(max_workers=1)
    future = executor.submit(func, *args, **kwargs)
    try:
        return future.result(timeout=timeout_seconds)
    except FutureTimeout:
        return {"ok": False, "error": f"Tool timed out after {timeout_seconds}s"}
    finally:
        executor.shutdown(wait=False)


if __name__ == "__main__":
    print("Fast call:")
    print(call_with_timeout(slow_get_order_status, 2, "ORD-1001", delay=0))
    print("Slow call:")
    print(call_with_timeout(slow_get_order_status, 1, "ORD-1001", delay=3))
