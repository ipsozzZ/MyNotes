import time
from collections.abc import Callable
from functools import wraps
from typing import ParamSpec, TypeVar

P = ParamSpec("P")
R = TypeVar("R")


# 不带参数的装饰器
def timer[**P, R](func: Callable[P, R]) -> Callable[P, R]:
    print("timer 0000")

    @wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        print("timer wrapper 11111")
        start = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            elapsed = time.perf_counter() - start
            print(f"timer wrapper call {func.__name__} took {elapsed * 1000:.2f}ms")

    return wrapper


# 不带参数的装饰器示例
@timer
def slow_add(a: int, b: int) -> int:
    print("slow_add 0000")
    time.sleep(0.1)
    return a + b


# 带参数的装饰器（三层函数嵌套）(注意这里的参数是装饰器自己的参数，而不是被装饰函数的参数)
# 为啥需要三层：第一层用来接收参数，然后就是一个
def retry(
    max_attempts: int = 3,
    delay: float = 0.5,
    exceptions: tuple[type[BaseException], ...] = (Exception,),
) -> Callable[[Callable[P, R]], Callable[P, R]]:
    def decorator(func: Callable[P, R]) -> Callable[P, R]:
        print("retry decorator 0000")

        @wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            print("retry decorator wrapper 11111")
            last: BaseException | None = None
            re_cnt = 0
            for attempt in range(1, max_attempts + 1):
                try:
                    if re_cnt <= 0:
                        raise TypeError  # 测试重试
                    return func(*args, **kwargs)
                except exceptions as e:
                    last = e
                    if attempt < max_attempts:
                        print(f"attempt {attempt} failed: {e!r}, retrying...")
                        time.sleep(delay)
                finally:
                    print(f"重试次数：{re_cnt}")
                    re_cnt += 1

            assert last is not None
            raise last

        return wrapper

    return decorator


# 带参数的装饰器使用示例
@retry(max_attempts=3, delay=0.1)
def flaky() -> str:
    print("flaky test")
    return "flaky"


# 多个装饰器叠加的顺序
# 离函数最近的装饰器最先被应用，但最外层的包装体最先被执行。
# 调用时执行顺序：timer 的外层先执行 → retry 的内层 → multi_dec 本体。（即timer(retry(multi_dec))）
@timer
@retry(max_attempts=3, delay=0.1)
def multi_dec() -> str:
    print("multi_dec test")
    return "multi_dec test"


# 类装饰器与__call__
# 类装饰器的优势：可以保存状态（count、缓存、连接池），不用往 wrapper 闭包上挂 wrapper.count = 0 这种 hack。functools.lru_cache 就是这种思路的变体。
class CountCalls[**P, R]:  # 注意这里的 ** 是标记这个类型参数是 ParamSpec 种类
    def __init__(self, func: Callable[P, R]) -> None:
        self.func = func
        self.count = 0
        print("CountCalls 00000000")
        wraps(func)(self)

    def __call__(self, *args: P.args, **kwargs: P.kwargs) -> R:
        self.count += 1
        print("CountCalls 00000000")
        return self.func(*args, **kwargs)


# 类装饰器使用示例
@CountCalls
def hello() -> None:
    print("hello")
