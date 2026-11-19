from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Iterator
from pathlib import Path

from hello_python.f_timer import Timer, time_calc


# with 上下文管理器会自动关闭
def read_lines(path: Path) -> Iterator[str]:
    # 逐行产出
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
        parts = line.split(maxsplit=2)
        if len(parts) >= 2:
            yield parts[1]


def count_levels(levels: Iterator[str]) -> Counter[str]:
    with time_calc():
        return Counter(levels)


def log_main() -> None:
    with Timer():
        parser = argparse.ArgumentParser(description="统计日志文件中的 level 分布")
        parser.add_argument("path", type=Path, help="日志文件路径")
        args = parser.parse_args()

        levels = extract_level(clean(read_lines(args.path)))
        stats = count_levels(levels)

        for level, count in stats.most_common():
            print(f"{level:>8}:{count}")
