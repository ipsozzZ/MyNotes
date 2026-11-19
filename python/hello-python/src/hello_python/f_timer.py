from __future__ import annotations

import time
from collections.abc import Generator
from contextlib import contextmanager
from typing import Literal


# 函数执行时间统计
class Timer:
    def __enter__(self: Timer) -> Timer:
        import time

        self.start = time.time()
        return self

    def __exit__(
        self: Timer,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TypeError | None,
    ) -> Literal[False]:
        import time

        end = time.time()
        print(f"执行时间:{end - self.start:.2f}秒")
        return False


@contextmanager
def time_calc() -> Generator[None, None, None]:
    start = time.time_ns()
    try:
        yield
    finally:
        end = time.time_ns()
        print(f"time_calc计算执行时间:{end - start:.2f}纳秒")
