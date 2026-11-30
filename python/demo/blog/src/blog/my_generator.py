# python 生成器

from collections.abc import Generator, Iterable, Iterator

# 简单生成器


def averager() -> Generator[float | None, float]:
    total = 0.0
    count = 0
    average: float | None = None
    while True:
        term = yield average
        total += term
        count += 1
        average = total / count


# yield from 委托


def chain(*iter: Iterable[str]) -> Iterator[str]:
    for it in iter:
        yield from it  # 等价于


tp = ("a", "b", "c")
g = chain(*tp)
print(next(g))
print(next(g))


def generator_test() -> None:
    print("generator_test start!!!!")
    # avg = averager()
    # print(next(avg))
    # print(avg.send(10))
    # print(avg.send(20))
    # print(avg.send(30))

    # 注意：必须先预激，才能调用send(v)。预激的方式调用next(avg) 或者 avg.send(None)

    # avg1 = averager()
    # print(
    #     f"do next: {next(avg1)}"
    # )  # 打开源码，其实就是调用了 avg1.send(None) 所以，主动 avg1.send(None) 也是可以的
    # print(avg1.send(100))
    # print(avg1.send(200))
    # print(avg1.send(300))
    # print(avg1.send(400.6))

    tp = ("a", "b", "c")
    g = chain(*tp)
    print(next(g))
    print(next(g))
    # l = list()
    # print(l)
