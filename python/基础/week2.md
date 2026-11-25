# 第二周：数据模型与函数式特性

本周是整份计划里**最不能跳过的部分**。装饰器、生成器、上下文管理器这三样，在 Go/Java 里没有直接对等物，但它们是 Python 工程代码的骨架——你读 `fastapi`、`pydantic`、`pytest`、`click` 的源码，几乎每一页都在用它们。

本周验收标准：能**从零手写**带参数的装饰器、生成器管道、自定义上下文管理器，并解释清楚它们为什么这样设计。

---

## Day 1–2：一等函数与装饰器

### 先建立三个基本认知

**① 函数是对象，和 int、str 一样。**

```python
def greet(name: str) -> str:
    return f"hi {name}"

print(type(greet))          # <class 'function'>
print(greet.__name__)       # 'greet'
alias = greet               # 赋值不调用
print(alias("go"))          # 'hi go'

# 能放进数据结构、能当参数、能当返回值
handlers = {"a": greet}
def apply(f: Callable[[str], str], arg: str) -> str:
    return f(arg)
```

Java 要 `Function<String, String>` 这样的函数式接口，Go 要 `func(string) string` 类型——Python 直接就是对象，没有单独的类型声明。**这就是"一等函数"**，`functools.partial`、`map`、`sorted(key=...)` 全部依赖它。

**② `@decorator` 是纯语法糖。**

```python
@timer
def work() -> None: ...

# 完全等价于：
def work() -> None: ...
work = timer(work)
```

**关键：装饰器在模块导入时执行一次**（`work = timer(work)` 那行），不是在每次调用 `work()` 时执行。Go 中间件是运行时组装请求链，Java 注解靠反射在运行时或编译期处理——Python 装饰器是**导入期就把函数对象替换掉**。

**③ 装饰器必须返回一个新的可调用对象**（或者同一个），否则被装饰的名字就变成 `None` 了。

### 实验 1：最小装饰器 + `functools.wraps`

```python
import time
from collections.abc import Callable
from functools import wraps
from typing import ParamSpec, TypeVar

P = ParamSpec("P")
R = TypeVar("R")


def timer(func: Callable[P, R]) -> Callable[P, R]:
    @wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        start = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            elapsed = time.perf_counter() - start
            print(f"{func.__name__} took {elapsed * 1000:.2f}ms")

    return wrapper


@timer
def slow_add(a: int, b: int) -> int:
    time.sleep(0.1)
    return a + b

print(slow_add(1, 2))
print(slow_add.__name__)   # 'slow_add' —— 没有 @wraps 这里会是 'wrapper'
```

`ParamSpec` 是 mypy strict 下写装饰器的正确姿势：它让 `slow_add` 的类型在装饰后**保持不变**（参数类型、返回类型都能推出来）。写成 `Callable[..., Any]` 也能过，但 strict 模式会警告，而且调用方拿不到类型检查。

**`@wraps(func)` 是必须的**，它复制 `__name__`、`__doc__`、`__module__`、`__qualname__`、`__annotations__`、`__dict__`、`__wrapped__`。没有它，pytest 报错时函数名全是 `wrapper`，调试痛苦。

### 实验 2：带参数的装饰器（三层结构）

```python
def retry(
    max_attempts: int = 3,
    delay: float = 0.5,
    exceptions: tuple[type[BaseException], ...] = (Exception,),
) -> Callable[[Callable[P, R]], Callable[P, R]]:
    def decorator(func: Callable[P, R]) -> Callable[P, R]:
        @wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            last: BaseException | None = None
            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last = e
                    if attempt < max_attempts:
                        print(f"attempt {attempt} failed: {e!r}, retrying...")
                        time.sleep(delay)
            assert last is not None
            raise last
        return wrapper
    return decorator


@retry(max_attempts=3, delay=0.1)
def flaky() -> str:
    ...
```

三层结构记住口诀：

```
@retry(max_attempts=3)   ← 第一层：装饰器工厂，接收参数，返回 decorator
def f(): ...             ← decorator(f) → wrapper
                          ← 第二层：decorator，接收函数，返回 wrapper
                          ← 第三层：wrapper，真正执行的包装体
```

**什么时候需要三层？** 装饰器要带参数时。不带参数就两层（`@timer`），带参数就必须三层（`@retry(3)`）。

**最容易忘的坑**：`@retry` 忘了写括号，等价于 `f = retry(f)`，`max_attempts` 变成传入的 `f`——运行到函数里才炸，类型也未必能抓。写装饰器工厂时一律在类型签名上标清楚。

### 实验 3：多个装饰器叠加的顺序

```python
@a
@b
def f(): ...

# 等价于：
f = a(b(f))

# 调用时执行顺序：a 的外层先执行 → b 的内层 → f 本体
```

**"离函数最近的装饰器最先被应用，但最外层的包装体最先被执行。"** 这个顺序在 `@app.route` + `@login_required` + `@cache` 叠加时会明显影响语义。

### 实验 4：类装饰器与 `__call__`

```python
class CountCalls:
    def __init__(self, func: Callable[P, R]) -> None:
        self.func = func
        self.count = 0
        wraps(func)(self)

    def __call__(self, *args: P.args, **kwargs: P.kwargs) -> R:
        self.count += 1
        return self.func(*args, **kwargs)


@CountCalls
def hello() -> None:
    print("hello")

hello(); hello()
print(hello.count)   # 2
```

类装饰器的优势：**可以保存状态**（`count`、缓存、连接池），不用往 `wrapper` 闭包上挂 `wrapper.count = 0` 这种 hack。`functools.lru_cache` 就是这种思路的变体。

### Day 1–2 小结

| 场景 | 用什么 |
|---|---|
| 无参包装（计时/日志/鉴权） | 两层：`def deco(func)` |
| 带参数包装（retry/limit/prefix） | 三层：`def deco(...) -> Callable[[Callable], Callable]` |
| 需要保存状态/可清理 | 类装饰器（`__init__` + `__call__`） |
| 装饰器工厂本身要复用 | 把 `decorator` 提取成单独函数 |
| 装饰类的方法 | 注意 `self` 的处理，必要时用 `descriptor`（进阶） |

---

## Day 3：生成器进阶

第一周已经会用 `yield` 做管道，这一周要理解**生成器的另一半：`yield` 是表达式，可以接收值**。这也是 Python 协程的起点（`asyncio` 的 `async/await` 就是它的演化）。

### 实验 1：`send` 与"预激"

```python
from collections.abc import Generator


def averager() -> Generator[float | None, float, None]:
    total = 0.0
    count = 0
    average: float | None = None
    while True:
        term = yield average     # yield 在这里既是"产出"也是"接收"
        total += term
        count += 1
        average = total / count


avg = averager()
print(next(avg))        # None   —— 预激到第一个 yield，准备接收
print(avg.send(10))     # 10.0
print(avg.send(20))     # 15.0
print(avg.send(30))     # 20.0
```

**关键概念**：
- `yield x` 会**暂停**，把 `x` 抛给调用者；再次 `next()`/`send(v)` 时，从暂停点**恢复**，`v` 成为 `yield` 表达式的结果。
- 生成器**必须先 `next()` 一次（预激）**，才能 `send` 非 `None` 值；否则 `TypeError: can't send non-None value to a just-started generator`。
- 有专门记住类型的习惯：`Generator[YieldType, SendType, ReturnType]`。

**Go/Java 对照**：Go 的 channel 是**推式**（生产者 `ch <- v` 主动推），生成器是**拉式**（消费者 `next()` 主动拉）。Java 的 Stream 只有推/拉的单向，不支持 `send` 回传值。这是 Python 独有的双向管道能力。

### 实验 2：`yield from` 委托

```python
def chain(*iterables: Iterable[str]) -> Iterator[str]:
    for it in iterables:
        yield from it     # 等价于 for x in it: yield x，但更快且能透传 send/throw


list(chain("ab", "cd", "ef"))   # ['a', 'b', 'c', 'd', 'e', 'f']
```

`yield from` 不只是语法简化——它会**把 `send`/`throw`/`close` 透传给子生成器**，同时捕获子生成器的 `return` 作为表达式的值（`value = yield from subgen`）。写协程调度器、递归生成器时必用。

### 实验 3：生成器只能消费一次

```python
gen = (x * 2 for x in range(3))
print(list(gen))    # [0, 2, 4]
print(list(gen))    # []   —— 已经耗尽
```

生成器是**单次迭代器**，内部游标用完就没了。这是 Go/Java 程序员最容易踩的坑——Java Stream 有明确的一次性语义，但 Python 的生成器**不会报错，只是静默返回空**，导致 bug 非常隐蔽。

**规避方式**：
- 生成器参数如果要在函数里多次遍历，**先物化成 list**：`data = list(gen)`
- 需要可重复迭代的轻量"惰性视图"，写自定义类实现 `__iter__` 返回新迭代器（而不是用生成器函数）

### 实验 4：生成器管道的实战形态

```python
def read_lines(path: Path) -> Iterator[str]:
    with path.open("r", encoding="utf-8") as f:
        yield from f

def parse(lines: Iterator[str]) -> Iterator[tuple[str, int]]:
    for line in lines:
        ts, _, rest = line.partition(" ")
        if rest:
            yield ts, len(rest)

def aggregate(pairs: Iterator[tuple[str, int]]) -> Iterator[tuple[str, int]]:
    from collections import defaultdict
    buckets: dict[str, int] = defaultdict(int)
    for ts, n in pairs:
        buckets[ts[:7]] += n          # 按月聚合
    yield from buckets.items()
```

**内存恒定，延迟计算**，这跟 Java Stream 的 `filter/map/collect` 链式调用思路相同，但 Python 的生成器是**从头到尾惰性**的——Java Stream 的末端操作（`collect`）会触发一次性全量拉取，生成器则允许你 `next()` 一个一个走。

---

## Day 4：上下文管理器

`with` 语句 ≈ Java 的 try-with-resources / Go 的 `defer`，但**更通用**：不限于资源，任何"进入时需要准备、离开时需要清理"的逻辑都能用。

### 实验 1：手写 `__enter__` / `__exit__`

```python
class Timer:
    def __init__(self, label: str = "") -> None:
        self.label = label
        self.elapsed: float = 0.0

    def __enter__(self) -> "Timer":
        self.start = time.perf_counter()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> bool:
        self.elapsed = time.perf_counter() - self.start
        print(f"{self.label} took {self.elapsed:.3f}s")
        return False    # False 表示不吞异常


with Timer("load") as t:
    do_something()
print(t.elapsed)
```

**`__exit__` 返回值的语义要记清**：
- `return False`（或 `None`）→ 异常**继续向外传播**（正常做法）
- `return True` → 异常**被吞掉**，`with` 块外的代码看不到

`contextlib.suppress` 就是靠这个机制实现的：

```python
from contextlib import suppress

with suppress(FileNotFoundError):
    Path("nope.txt").unlink()
```

**Go 对照**：Go 的 `defer` 无法"吞"panic（除非 `recover()`），Python 的 `__exit__` 天然可以决策是否吞异常——能力更强，也更容易误用。**默认写 `return False`**，除非你非常确定。

### 实验 2：`@contextmanager` 装饰器（九成场景推荐）

手写类要写四个方法太啰嗦，绝大多数情况用 `contextlib.contextmanager` 把生成器变成上下文管理器：

```python
from contextlib import contextmanager
from collections.abc import Iterator

@contextmanager
def transaction(conn: Connection) -> Iterator[Connection]:
    conn.begin()
    try:
        yield conn          # yield 之前 = __enter__，yield 之后 = __exit__
        conn.commit()
    except Exception:
        conn.rollback()
        raise                # 重新抛出，不吞异常
    finally:
        conn.close()         # 无论成功失败都清理
```

规则非常固定，背下来：

| 代码位置 | 对应 |
|---|---|
| `yield` 之前 | `__enter__`，直到 `yield` |
| `yield` 的值 | `as` 后面接收的对象 |
| `yield` 之后 | `__exit__` 正常路径（无异常） |
| `except` + `raise` | `__exit__` 异常路径，**必须 raise** 或主动吞 |
| `finally` | 无论成功失败都执行的清理 |

**最常见的 bug**：`except` 分支里吞了异常但不 `raise`，导致 `with` 块外的 `try/except` 失效；或者干脆忘了 `try/finally`，`with` 块抛异常时资源没清理。

### 实验 3：`ExitStack` 管理动态数量的资源

```python
from contextlib import ExitStack

def process_all(paths: list[Path]) -> None:
    with ExitStack() as stack:
        files = [stack.enter_context(p.open()) for p in paths]
        # 所有文件在 with 块结束时按 LIFO 顺序关闭
        for f in files:
            ...
```

**Java 对照**：没有直接对等物，最接近的是自己维护 `List<AutoCloseable>` + 倒序 `close()`。`ExitStack` 的价值是**资源数量运行时才知道**时（读一批文件、开 N 个连接），代码依然线性。

### 上下文管理器 vs `try/finally`

Go 程序员第一反应是"这不就是 defer 吗"——差异：

| | `try/finally` | `with` |
|---|---|---|
| 语义焦点 | 保证清理 | 表达"作用域"，通常含资源 |
| 异常吞没 | 不可能 | `__exit__` 返回 True 可吞 |
| 可复用 | 代码块 | 对象化、可组合（`ExitStack`） |
| 惯用度 | 底层/兜底 | **日常首选** |

**惯例：只要能包成 `with` 就包**，Python 代码里裸 `try/finally` 出现在你确实在写资源管理器本身的场景。

---

## Day 5：数据模型（dunder）+ `collections` / `itertools`

数据模型这部分，从 Java 来的人会感觉很熟悉（重写 `Object` 的方法），但 Python 把 dunder 协议的覆盖面做得非常广——`__getitem__` 一实现，对象自动可切片、可迭代、可 `in`。

### 实验 1：`__repr__` / `__eq__` / `__hash__`

```python
from dataclasses import dataclass, field

@dataclass(frozen=True)
class Point:
    x: float
    y: float
```

这一个装饰器就生成了 `__init__` / `__repr__` / `__eq__` / `__hash__`（`frozen=True` 才会生成 `__hash__`）。**日常写数据类，先想 `@dataclass`**，别手写。

但要理解它背后的规则：

- **`__repr__` vs `__str__`**：`repr` 面向开发者（调试、日志），`str` 面向用户。`print(obj)` 优先 `__str__`，没有则退化 `__repr__`。**日志里 `%r` 或 `f"{x!r}"` 用 `repr`，字段带引号更易读**。
- **重写 `__eq__` 后 `__hash__` 会被自动置为 `None`**，对象变成不可哈希，不能放进 `set`/`dict` 键。因为"相等"和"可变"两个契约冲突。`@dataclass(frozen=True)` 帮你同时实现 `__hash__`，这是它被推荐的原因。

### 实验 2：`__getitem__` 让对象自动可迭代

```python
class Deck:
    def __init__(self) -> None:
        self._cards = [Card(rank, suit) for suit in SUITS for rank in RANKS]

    def __len__(self) -> int:
        return len(self._cards)

    def __getitem__(self, index: int | slice) -> Card | list[Card]:
        return self._cards[index]
```

只需 `__len__` 和 `__getitem__`，这个类就免费获得：
- `for c in deck` 可迭代（`for` 发现没有 `__iter__` 会退而用 `__getitem__(0), (1), ...` 直到 `IndexError`）
- `deck[0]` / `deck[-1]` / `deck[1:3]` 可索引可切片
- `len(deck)` 可用
- `if card in deck` 可用（`in` 靠 `__contains__`，没有则用 `__iter__`）

**Go/Java 对照**：Java 要显式实现 `Iterable`，Go 的 `range` 只对内置类型生效。Python 的"协议"是鸭子类型——**只要实现对应 dunder，就被自动识别**。这就是 Python "隐式接口"的核心机制。

### 实验 3：`__call__` 让实例可调用

```python
class Normalizer:
    def __init__(self, mean: float, std: float) -> None:
        self.mean, self.std = mean, std

    def __call__(self, x: float) -> float:
        return (x - self.mean) / self.std

norm = Normalizer(mean=0.0, std=1.0)
print(norm(3.0))   # 3.0，对象像函数一样被调用
```

**典型用途**：`functools.partial` 之外，需要保存配置状态的"函数"（预处理、handler、state machine 转换）。FastAPI 的依赖、PyTorch 的 `nn.Module` 都大量用这个。

### `collections` 快速清单

| 类型 | 用途 | 和标准类型对比 |
|---|---|---|
| `defaultdict(factory)` | 缺 key 自动调 factory 生成默认值 | 比 `dict.get(k, default)` 简洁，但**访问不存在的 key 会插入**（易踩） |
| `Counter(iterable)` | 频率统计 | `most_common(n)` 拿 Top-N |
| `deque(maxlen=N)` | 双端队列 | `appendleft/popleft` O(1)；`maxlen` 自动丢最老的 |
| `namedtuple` | 轻量不可变记录 | 尽量用 `@dataclass(frozen=True)` 替代，后者更好用 |
| `OrderedDict` | 有序字典 | 3.7+ 普通 `dict` 已有序，基本用不上了 |
| `ChainMap(*dicts)` | 多个 dict 组合视图 | 配置覆盖场景 |

### `itertools` 高频组合

```python
from itertools import chain, groupby, islice, product, combinations, count, takewhile

list(chain("ab", "cd"))                           # ['a', 'b', 'c', 'd']
list(product("ab", "12"))                         # [('a','1'),('a','2'),('b','1'),('b','2')]
list(islice(count(1), 5))                         # [1, 2, 3, 4, 5]
list(groupby(sorted(data, key=key), key=key))     # 需要先按同一 key 排序
```

**`groupby` 的特殊坑**：它**只合并相邻的相同 key**，不像 SQL `GROUP BY` 全局分组。用之前必须先 `sorted` 按 key 排。这点和 Java Stream 的 `Collectors.groupingBy` 有本质区别。

---

## Day 6–7：验收项目

**目标**：把第一周的 `logstat` 升级成一个"带缓存、可重试、可计时、带配置、带 Top-N 和按时间聚合"的成熟工具。

### 需求

- 命令行参数：文件路径、`--top N`、`--level` 过滤、`--retry` 次数（模拟远端读取）
- 用 `@timer` 装饰主要处理函数
- 用 `@retry` 装饰文件读取函数（模拟 IO 抖动）
- 用 `@lru_cache` 或自己写的缓存装饰器缓存某处计算
- 用 `with transaction(...)` 风格管理资源（此处可以用"打开文件句柄"或"临时目录"作为资源示例）
- 生成器管道保持内存恒定
- 用 `Counter.most_common` 输出 Top-N
- 用 `itertools.groupby` 输出按小时/按天的统计

### 关键代码骨架

```python
# src/logstat/logstat.py
from __future__ import annotations

import logging
import time
from collections import Counter, defaultdict
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from functools import wraps
from pathlib import Path
from typing import ParamSpec, TypeVar

P = ParamSpec("P")
R = TypeVar("R")

logger = logging.getLogger(__name__)


# ---------- 装饰器 ----------

def timer(func: Callable[P, R]) -> Callable[P, R]:
    @wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        start = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            logger.info("%s took %.3fms", func.__name__, (time.perf_counter() - start) * 1000)
    return wrapper


def retry(max_attempts: int = 3, delay: float = 0.1):
    def decorator(func: Callable[P, R]) -> Callable[P, R]:
        @wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            last: Exception | None = None
            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except (OSError, TimeoutError) as e:
                    last = e
                    logger.warning("attempt %d failed: %s", attempt, e)
                    if attempt < max_attempts:
                        time.sleep(delay)
            assert last is not None
            raise last
        return wrapper
    return decorator


def counted(func: Callable[P, R]) -> Callable[P, R]:
    @wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        wrapper.calls += 1
        return func(*args, **kwargs)
    wrapper.calls = 0          # type: ignore[attr-defined]
    return wrapper


# ---------- 上下文管理器 ----------

@contextmanager
def log_duration(label: str) -> Iterator[None]:
    t0 = time.perf_counter()
    try:
        yield
    finally:
        logger.info("[%s] %.3fs", label, time.perf_counter() - t0)


# ---------- 处理管道 ----------

@retry(max_attempts=3, delay=0.05)
def open_and_iter(path: Path) -> Iterator[str]:
    # 注意：生成器在这里返回，但打开文件的时机在首次迭代
    f = path.open("r", encoding="utf-8")
    def _iter() -> Iterator[str]:
        with f:
            yield from f
    return _iter()


def clean(lines: Iterator[str]) -> Iterator[str]:
    for line in lines:
        s = line.strip()
        if s and not s.startswith("#"):
            yield s


def parse(lines: Iterator[str]) -> Iterator[tuple[str, str, str]]:
    """yield (timestamp, level, message)"""
    for line in lines:
        parts = line.split(maxsplit=2)
        if len(parts) == 3:
            yield parts[0], parts[1], parts[2]


def filter_level(pairs: Iterator[tuple[str, str, str]], level: str) -> Iterator[tuple[str, str, str]]:
    if not level:
        yield from pairs
    else:
        for p in pairs:
            if p[1] == level:
                yield p


@timer
def aggregate(pairs: Iterator[tuple[str, str, str]]) -> Counter[str]:
    return Counter(level for _, level, _ in pairs)


@timer
def aggregate_by_hour(pairs: Iterator[tuple[str, str, str]]) -> list[tuple[str, int]]:
    # 需要先按小时排序才能用 groupby
    from itertools import groupby
    enriched = sorted((ts[:13], 1) for ts, _, _ in pairs)   # 注意这里物化了，仅演示
    return [(hour, sum(1 for _ in grp)) for hour, grp in groupby(enriched, key=lambda x: x[0])]


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    ...
```

### 特别注意的坑

**① `@retry` 包生成器函数不管用**。生成器函数的调用本身**不会执行函数体**，只是返回生成器对象；真正出错是在迭代时。所以 `retry` 必须**包住"返回可迭代对象"这个动作**，或者干脆改成**在 `_iter()` 内部重试**。

正确做法是让重试逻辑覆盖实际 IO：

```python
def open_and_iter(path: Path) -> Iterator[str]:
    @retry(max_attempts=3, delay=0.05)
    def _open() -> list[str]:
        with path.open("r", encoding="utf-8") as f:
            return f.readlines()   # 或改成迭代时重试
    yield from _open()
```

或者更精细地，在生成器内部 `try/except` 包裹 `next()`。**这个坑（"装饰器作用于生成器只装饰了创建而非消费"）是 Python 里非常高频的踩坑点，务必自己动手验证一遍。**

**② `Counter` 的 `most_common(N)` 返回的是 `list[tuple[str, int]]`，不是 `Counter`**，需要再构造或直接迭代。

**③ `groupby` 前必须 `sorted`**，否则相邻不同 key 会被拆成多组。

**④ 生成器一次消费**：`aggregate` 和 `aggregate_by_hour` 都消费了 `pairs`，如果两个都调用同一个 `pairs` 生成器，第二个会拿到空。**要么重传新管道，要么在入口 `list()` 物化一次**。

### 质量门禁

```bash
uv run ruff check . && uv run ruff format --check . && uv run mypy src/ && uv run pytest
```

另外**写测试**覆盖：

- `clean` 跳过空行/注释
- `parse` 处理畸形行（不足 3 段）不崩
- `filter_level` 空 level 透传
- 管道端到端：临时目录放个假日志，跑完整流程，断言 `Counter` 结果
- `retry` 用一个前两次失败第三次成功的假函数测
- `timer` 用 `capsys` 抓日志或 mock `time.perf_counter`

---

## 第二周自检问题

能**不看资料**答出来，第二周过关：

1. `@timer` 在**什么时候**执行？是每次调用 `func()` 时还是定义时？这决定了什么设计约束？
2. 为什么需要 `@wraps(func)`？不写会破坏哪些东西？
3. 装饰器为什么带参数时必须三层？如果写成两层会发生什么错误？
4. `@a` 在 `@b` 外层时，运行时 `a` 和 `b` 谁先执行？等价函数表达式是什么？
5. `yield` 为什么被称为"表达式"而不是"语句"？`send` 为什么必须先 `next` 一次？
6. 生成器被消费两次会怎样？怎么防止？
7. `@contextmanager` 装饰的函数里，`try/finally` 和 `yield` 的位置怎么对应 `__enter__` / `__exit__`？
8. `__exit__` 返回 `True` 和 `False` 的差异？举一个 `True` 的合理用途。
9. 实现了 `__eq__` 但不实现 `__hash__`，对象还能放进 `set` 吗？为什么？
10. `@retry` 装饰在 `def f() -> Iterator[T]` 上，和装饰在 `def f() -> T` 上，行为差在哪？为什么？

如果 1、2、3、5、7、10 能立刻说清机制而不是"大概记得"，第二周可以收工。下一周进入 **OOP + 类型系统**：`dataclass` 进阶、`Protocol`（你在 Go 侧的隐式接口直觉会派上用场）、`TypeVar` 泛型、MRO 与 `super()` 的真实行为。
