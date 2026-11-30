# from blog.my_decorator import hello

# from blog.my_generator import generator_test
# from blog.special_rule import test_sp_rule

from blog.my_class import test_my_class


def main() -> None:
    print("Hello from blog!")

    """
    # def bad(x: int, acc=None):
    #     if acc is None:
    #         acc = [22]
    #     acc.append(x)
    #     return acc

    # sli = [33, 11, 44, 55]
    # print(bad(1))
    # print(bad(2, sli))

    # 迭代器
    # it = iter(sli)
    # for _ in range(len(sli)):
    #     print(next(it) is None)

    # print(next(it))
    # for e in sli:
    #     print(e)

    # x=1
    # class CountDown:
    #     def __init__(self, max: int) -> None:
    #         self.current = 0
    #         self.top = max

    #     def __iter__(self):
    #         return self

    #     def __next__(self) -> int:
    #         if self.current >= self.top:
    #             raise StopIteration
    #         value = self.current
    #         self.current += 1
    #         return value

    # def changeX():
    #     nonlocal x
    #     x = 10

    # b = CountDown(20)
    # for n in b:
    #     x = n
    #     print(n)

    # changeX()
    # print("x===",x)

    # 列表推导式
    # sq = [x * x for x in range(5)]

    # 列表惰性推导式
    # sqLazy = (x * x for x in range(5))

    # print(sq)
    # print(sqLazy)
    # print(next(sqLazy))
    # print(next(sqLazy))
    # print(next(sqLazy))

    # print(slow_add(1, 2))
    # print(slow_add.__name__)

    # 字典(dict)
    # m = {"a": 1, "b": 2}
    # m1 = {"a": 1, "b": "2"}
    # m2 = {"a": 1, 2: "b", 3:3}
    # print(type(m))
    # print(type(m1))
    # print(m2 is dict)

    # l = {"1", 2, "3", 4, 'a', 'bc', "d", 1, 1} # 集合(set)
    # print(type(l))
    # l.add(0)
    # print(l)

    # l1 = [1, 2, "3", 'a'] # 列表
    # print(type(l1))

    # p = (9, 6, 2, 3, 'ee') # 元组
    # print(type(p))
    # print(p[1])
    # print(p)
    # for name in m:
    #     print(name)
    #     print(m[name])

    # try:
    #     c = 1/2
    #     print(c)
    #     raise IOError
    # except SystemError as e:
    #         print("except SystemError=====",repr(e))
    # except IOError as oe:
    #         print("except IOError=====",repr(oe))
    # except:
    #      print("deal any error")
    # finally:
    #     print("final")

    # try:
    #     c = 1/2
    #     print(c)
    #     raise IOError
    # except* SystemError as e:
    #         print("except SystemError=====",repr(e))
    # except* IOError as oe:
    #         print("except IOError=====",repr(oe))
    # # except*: # 不存在的写法
    # finally:
    #     print("final")

    # 在 finally 子句执行期间程序将不能获取到异常信息。
    # def f():
    #     try:
    #         1 / 0
    #     finally:
    #         return 42 # finally中使用 return、break、continue等表达式时,会丢弃掉try中抛出的除数为0的异常,正式环境避免这种用法,否则会导致不易察觉的问题,可以使用ruff check 工具发现此类问题。所以ruff + mypy的静态代码检查套件是非常有必要的

    # print(f())

    # def f():
    #     try:
    #         1 / 0
    #     finally:
    #         print("final")
    #     return 44
    # print(f())

    # python 版本的 switch case。支持复杂模式匹配(元组、列表、字典、对象等)。可使用 | 符号在单个 case 中匹配多个值。支持守卫条件(if 子句)进一步过滤。‌‌
    # match 1,2:
    #     case 1, 2:
    #         print("succ")
    #     case 3 | 4:
    #         print("3或者4")
    #     case _:
    #         print("default")

    #  while 用法
    # l = [1,2,3,3,5,2,1,4]
    # while len(l) > 0:
    #     v = l.pop()
    #     print(v)

    # 函数参数中的`**`用法
    # def func(**kwds): pass # 可以接收任意多个关键字参数,函数里会以字典形式拿到。
    # def abc(a:int ,b: int, **kv: int) -> int:
    #     sum = a+b
    #     for key, val in kv.items():
    #         print(f"{key}:{val}")
    #         sum += val
    #     return sum

    # 关键字参数
    # print(abc(a=1, b=2, c=3, d=1))
    # print(abc(**{"a":1, "b":2, "c":3, "d":1}))

    # dict1 = {'x': 1, 'y': 2}
    # func(**dict1) # 相当于 func(a=1, b=2),把字典解包成关键字参数传进去。‌
    # def calc(x: int, y: int) -> int:
    #     return x+y

    # print(calc(**dict1)) # 注意：dict的key需要与参数名一样,且参数列表数量一致,否则报错

    # 函数参数中的`*`用法
    # def test(*args): # *args‌: 把所有传入的位置参数打包成一个‌元组‌。

    # 位置参数
    # add(1,2,3)
    # nums=[1,2,3] // 不一定是list，而是：前面带有 * 的可迭代对象
    # add(*nums) # 在调用函数时: 把列表、元组等可迭代对象展开成位置参数。

    # 注意单独一个*时
    # def test(a, *, b, c) # 用于强制其后的参数必须以关键字方式传入。即: test(1, b=2,c=2), 否则报错
    # def test(a, *, b,c) -> int:
    #     return a+b+c
    # print(test(1,b=2,c=3))

    # slow_add(1, 2)
    print("==============================================")
    # multi_dec()
    # hello()
    # hello()
    # hello()
    # print(hello.count)
    # test_sp_rule()

    """

    # test_sp_rule()

    # generator_test()

    test_my_class()
