

第一周的目标不是“学会 Python 语法”，而是**把工具链一次性配好，并把 Go/Java 的直觉校准到 Python 的实际行为上**。语法三天就能看完，但下面这些行为差异如果不亲手跑一遍，后面会反复踩。

---

## Day 1：环境工具链（半天）

**不要用系统 Python，不要碰 `pip install` 到全局。**

### 安装 uv

```bash
# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows PowerShell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

uv 是当前的事实标准，一个二进制同时替代 pyenv + pip + venv + poetry + pipx。类比：`go mod` + `go run` + `gvm` 的合体。

### 创建项目

```bash
uv init hello-python --app
cd hello-python
uv python install 3.12    # 安装指定 Python 版本，不污染系统
uv python pin 3.12        # 写入 .python-version
```

`uv init` 会生成 `pyproject.toml`，并在首次执行项目命令时自动创建 `.venv` 和 `uv.lock`。

理解这几个文件，它们对应你熟悉的生态：

| 文件 | 类比 |
|---|---|
| `pyproject.toml` | `go.mod` 的 require 段 + `pom.xml` 的 dependencies，但**所有工具的配置也统一放这里** |
| `uv.lock` | `go.sum`，锁定精确版本，**必须提交到 git** |
| `.python-version` | 不完全是 `go.mod` 的 `go 1.x`，它告诉 uv 用哪个解释器创建 venv |
| `.venv` | 隔离环境，**不提交**，相当于每个项目独立的 GOPATH 或 JVM classpath |

### 添加依赖

```bash
uv add httpx              # 生产依赖
uv add --dev ruff mypy pytest   # 开发依赖，类似 go.mod 里不带 // indirect 的那部分
```

不要用 `uv pip install` 管理项目依赖，它是给遗留工作流用的 drop-in replacement；项目依赖一律用 `uv add`。

### 配好 ruff + mypy

把下面这段写进 `pyproject.toml`。你从 Java 过来，**strict 模式是必须的**——它是你抵御动态语言运行时错误的第一道防线。

```toml
[tool.ruff]
line-length = 88
target-version = "py312"
src = ["src", "tests"]

[tool.ruff.lint]
select = [
    "E", "W", "F",   # pycodestyle + Pyflakes：基础正确性
    "I",             # isort：import 排序
    "B",             # bugbear：常见逻辑 bug（包括可变默认参数 B006）
    "C4",            # 推导式简化
    "UP",            # pyupgrade：用现代语法
    "SIM",           # 简化
    "S",             # bandit 风格安全检查
    "RUF",
]
ignore = ["E501", "S101"]   # 行宽交给 formatter；assert 在测试里允许

[tool.mypy]
python_version = "3.12"
strict = true
warn_return_any = true
warn_unused_ignores = true
disallow_untyped_defs = true
disallow_incomplete_defs = true
check_untyped_defs = true
```

这是社区当前推荐的组合：ruff 同时做 lint 和 format，mypy 在 CI 做严格类型门禁。

常用命令：

```bash
uv run ruff check .          # lint
uv run ruff format .         # format（替代 black）
uv run mypy src/             # 类型检查
uv run python main.py        # 在项目环境中运行，不需要手动 activate
```

`uv run` 的行为类似 `go run`：在隔离环境中执行，不污染 shell 的激活状态。

---

## Day 2–3：语言核心差异实验

下面每个片段**都在 `uv run python` 里亲手敲一遍**，不要只读。Go/Java 的直觉在这些地方会直接失效。

### 实验 1：一切皆引用绑定，赋值不是拷贝

```python
a = [1, 2, 3]
b = a          # 不是拷贝，b 和 a 绑定到同一个 list 对象
b.append(4)
print(a)       # [1, 2, 3, 4]

c = a[:]       # 切片是浅拷贝，新 list
c.append(5)
print(a)       # [1, 2, 3, 4]  —— 不受影响
```

Java 程序员容易把 `b = a` 想成对象引用赋值（对的），但 Python 里**没有“基本类型和对象类型”的区分**，`int`、`str` 也是对象，只是不可变，所以看起来像值传递。`id(a)` 可以看身份。

**Go 切片对比**：`s[1:3]` 是 view，共享底层数组；Python 的 `lst[1:3]` **一定拷贝**，产出全新 list。

### 实验 2：可变默认参数（B006）

```python
def append_to(element, to=[]):
    to.append(element)
    return to

print(append_to(1))   # [1]
print(append_to(2))   # [1, 2]   —— 不是 [2]
```

默认值在**函数定义时求值一次**，之后每次调用共享同一个 list。

**正确写法**：

```python
def append_to(element, to: list[int] | None = None) -> list[int]:
    if to is None:
        to = []
    to.append(element)
    return to
```

ruff 的 `B006` 规则会自动抓这个，所以上面配置里开了 `"B"`。

### 实验 3：闭包晚绑定

```python
funcs = []
for i in range(3):
    funcs.append(lambda: i)

print([f() for f in funcs])   # [2, 2, 2]，不是 [0, 1, 2]
```

Python 闭包捕获的是**变量名**，不是创建时的值；调用时才查找 `i`，此时循环已经结束，`i=2`。

修复方式是默认参数立即绑定：

```python
funcs = [lambda i=i: i for i in range(3)]
print([f() for f in funcs])   # [0, 1, 2]
```

或者用 `functools.partial`。Go 程序员注意：Go 1.22 之前也有类似的循环变量捕获问题，但 Python 的机制是**闭包晚绑定**，范围更广，不限于 `for` 循环。

### 实验 4：`is` vs `==`

```python
a = 256; b = 256
print(a is b)    # True，命中小整数池 -5..256

a = 257; b = 257
print(a is b)    # False（通常），257 不在池里

a = "hello"; b = "hello"
print(a is b)    # True（通常），字符串驻留
```

**规则：`is` 只用于 `is None` / `is True` / `is False` 和哨兵对象。值比较永远用 `==`。**

你从 Java 来，Java 的 `==` 对引用比较的就是身份，容易“平移”成 Python 的 `is`——这是高危操作。Python 的 `==` 才是你 Java 里 `equals` 的语义。

### 实验 5：`for` 不靠下标，靠迭代协议

```python
my_list = [10, 20, 30]

it = iter(my_list)     # 获取迭代器，等价于 Java 的 list.iterator()
print(next(it))        # 10
print(next(it))        # 20
print(next(it))        # 30
# next(it)  -> StopIteration
```

Python 的 `for x in obj` 底层是：`iter(obj)` 拿迭代器，反复 `next()`，捕获 `StopIteration` 结束。

**和 Java 的关键差异**：Java 用 `hasNext()` 提前判断（LBYL）；Python 直接取，没有就抛 `StopIteration`（**EAFP**：Easier to Ask for Forgiveness than Permission）。这个哲学贯穿整个 Python，包括文件操作、字典取值、类型检查。

自定义一个迭代器，感受协议：

```python
class CountDown:
    def __init__(self, start: int) -> None:
        self.current = start

    def __iter__(self):
        return self

    def __next__(self) -> int:
        if self.current < 0:
            raise StopIteration
        value = self.current
        self.current -= 1
        return value

for n in CountDown(3):
    print(n)   # 3, 2, 1, 0
```

对应 Java 的 `Iterable` + `Iterator`，但 Python 靠**鸭子类型**：不要求显式 `implements`，只要有 `__iter__` 和 `__next__` 就能被 `for` 消费。

### 实验 6：作用域 LEGB 与 `nonlocal`

```python
def outer():
    x = 1
    def inner():
        nonlocal x   # 没有这一行，x = 2 会创建新的局部变量，外层 x 不变
        x = 2
    inner()
    return x

print(outer())   # 2
```

查找顺序是 Local → Enclosing → Global → Built-in。**函数内赋值默认创建局部名字**，想改外层用 `nonlocal`，想改模块级用 `global`。这和 Java 的 effectively final 捕获、Go 的直接引用修改都不一样，需要重新建立直觉。

### 实验 7：推导式与惰性求值

```python
# 列表推导式：立即求值，全部驻留内存
squares = [x * x for x in range(1_000_000)]

# 生成器表达式：惰性求值，按需产出
squares_lazy = (x * x for x in range(1_000_000))
next(squares_lazy)   # 0
```

列表推导式 ≈ Java Stream 的 `.collect(toList())` 之后的产物；生成器表达式 ≈ Stream 中间操作构建的管道，**单次遍历，不可重复使用**。Go 程序员可以类比 channel 的生产者，但生成器是**拉式**的，由消费者 `next()` 驱动。

---

## Day 4–5：验收项目

**目标**：写一个 CLI 文件处理工具，覆盖第一周所有知识点，**全程 ruff 无告警、mypy strict 通过**。

### 需求

一个命令 `logstat`：
- 接收一个日志文件路径（`argparse` 或 `typer`，二选一）
- 逐行读取，**不允许一次性读入内存**（用生成器）
- 过滤掉空行和以 `#` 开头的注释行（生成器管道）
- 提取每行的 level（`INFO` / `WARN` / `ERROR`），用 `collections.Counter` 聚合
- 输出统计结果

### 结构

```
hello-python/
├── pyproject.toml
├── src/
│   └── hello_python/
│       ├── __init__.py
│       └── logstat.py
└── tests/
    └── test_logstat.py
```

### 关键代码骨架

```python
# src/hello_python/logstat.py
from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Iterator
from pathlib import Path


def read_lines(path: Path) -> Iterator[str]:
    """逐行产出，内存恒定。"""
    with path.open("r", encoding="utf-8") as f:
        yield from f


def clean(lines: Iterator[str]) -> Iterator[str]:
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        yield stripped


def extract_level(lines: Iterator[str]) -> Iterator[str]:
    for line in lines:
        # 假设格式: "2026-11-03 INFO message..."
        parts = line.split(maxsplit=2)
        if len(parts) >= 2:
            yield parts[1]


def count_levels(levels: Iterator[str]) -> Counter[str]:
    return Counter(levels)


def main() -> None:
    parser = argparse.ArgumentParser(description="统计日志文件中的 level 分布")
    parser.add_argument("path", type=Path, help="日志文件路径")
    args = parser.parse_args()

    levels = extract_level(clean(read_lines(args.path)))
    stats = count_levels(levels)

    for level, count in stats.most_common():
        print(f"{level:>8}: {count}")


if __name__ == "__main__":
    main()
```

`from __future__ import annotations` 让类型注解延迟求值，避免运行时开销，也让你在旧版本上写新语法。

### 这个项目刻意覆盖了

| 知识点 | 落在哪 |
|---|---|
| `pathlib` 而非 `os.path` | `Path.open` |
| 生成器 + `yield from` | `read_lines` / `clean` / `extract_level` |
| 迭代器协议 | 管道全程是 `Iterator`，`for` 靠协议消费 |
| 推导式/生成器表达式的直觉 | 管道式惰性处理，不物化中间列表 |
| `collections.Counter` | 聚合 |
| `argparse` + `Path` 类型 | CLI 入口 |
| 类型注解 strict | 每个函数都有完整签名 |
| 切片/拷贝的警惕 | 日志逐行处理，避免隐式全量拷贝 |

### 测试（pytest）

```python
# tests/test_logstat.py
from pathlib import Path
from hello_python.logstat import clean, extract_level


def test_clean_skips_blank_and_comment() -> None:
    raw = ["\n", "# comment\n", "2026-11-03 INFO ok\n"]
    assert list(clean(iter(raw))) == ["2026-11-03 INFO ok"]


def test_extract_level() -> None:
    lines = iter(["2026-11-03 WARN disk\n", "2026-11-03 ERROR crash\n"])
    assert list(extract_level(lines)) == ["WARN", "ERROR"]
```

```bash
uv add --dev pytest
uv run pytest -q
```

### 质量门禁

```bash
uv run ruff check . && uv run ruff format --check . && uv run mypy src/ && uv run pytest
```

四条全绿，第一周才算通过。

---

## 第一周自检问题

能**不看资料**回答出来，就说明掌握了：

1. `b = a` 之后修改 `b`，什么情况下会改到 `a`？什么时候不会？
2. Python 切片和 Go 切片在内存语义上有什么本质区别？
3. 为什么 `def f(x=[])` 是 bug？正确写法是什么？哪个 ruff 规则会抓它？
4. `[lambda: i for i in range(3)]` 里每个 lambda 返回什么？为什么？怎么修？
5. `a is b` 什么时候可能和 `a == b` 结果不同？应该用哪个？
6. Python 的 `for` 循环怎么判断结束？和 Java 的 `hasNext()` 是什么关系？
7. `nonlocal` 解决什么问题？`global` 和它的边界在哪？
8. 生成器表达式和列表推导式在内存与可重复消费上的区别是什么？

如果第 1、3、4、6 题能立刻说出机制而不是“大概记得”，第一周可以收工。下一周进入**数据模型与函数式特性**：装饰器、生成器进阶、上下文管理器、`functools`，这些是 Go/Java 里没有直接对等物、但 Python 工程代码里无处不在的东西。