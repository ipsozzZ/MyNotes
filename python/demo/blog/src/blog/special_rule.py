# python 特殊语法记录

# * 用法：在函数定义中 def f(a, b, *, c)  表示 * 后的参数必须使用关键字参数的方式传参调用

# ** 用法：
# 1. 类型参数声明：class C[**P] / def f[**P]  PEP 695 泛型语法	标记这个类型参数是 ParamSpec 种类
# 2. 函数定义：def f(**kwargs)  参数打包	把多余的关键字参数收集成 dict
# 3. 函数调用：f(**d)  参数解包	把 dict 展开成关键字参数


# property 装饰器：是 Python 内置的装饰器，‌能把类的方法伪装成属性，让你用 obj.attr 的方式访问，同时还能在背后加校验或计算逻辑‌。‌‌
# @value.setter：能把类的方法伪装成属性，让你可以用 obj.attr = value 的方式设置属性
# @value.deleter ：删除值，用 @属性名.deleter 装饰同名方法，执行 del obj.age 时触发，可清理资源。‌‌
# _value：下划线属性名，命名约定：使用下划线前缀，遵循Python约定，受保护的内部属性使用单下划线前缀


from abc import ABC, abstractmethod


class Person:
    _nickname: str

    @property
    def name(self) -> str:
        return self._nickname

    @name.setter
    def name(self, n_name: str) -> None:
        if n_name != "":
            self._nickname = n_name
        else:
            raise ValueError("name is nil")

    @name.deleter
    def name(self) -> None:
        del self._nickname


# 多继承
# 了解MRO（简单来说就是：用来确定类的属性和方法查找顺序）
# class B(Type): ... class A(mataclass=B) : 类A为元类，若为指定元类，所有类的元类为Type。
# 元类：创建类的类，可以让你在创建类时介入创建过程，动态修改类的属性、方法，甚至强制检查类的结构。

# abstractmethod 装饰器用于标记该方法为抽象方法，子类必须实现被装饰的方法，否则无法实例化
# 注意：抽象方法所在的类必须继承 ABC，否则 abstractmethod 装饰器不会生效
# 注意：有抽象方法的类不能被实例化
# 注意：修饰__init__方法，会导致子类初始化异常，不建议这么做


class A:
    def hello(self) -> None:
        print("A")


class B(A):
    def hello(self) -> None:
        print("B")


class C(A, ABC):
    def hello(self) -> None:
        print("C")

    @abstractmethod
    def say(self) -> None:  # 抽象方法，子类必须实现该方法，否则无法实例化
        # subclass must impl it
        print("I'm C")


class D(C, B):
    def hello(self) -> None:
        print("D")
        return super().hello()

    def say(self) -> None:
        print("I'm D")


def test_sp_rule() -> None:
    # p = Person()
    # p.name = "ipso"
    # print(p.name)
    # del p.name
    # p.name = "gqm"
    # print(p.name)

    # p.name = ""
    # print(p.name)

    # d = D()
    # d.hello()
    # print(D.__mro__)  # 查看 MRO 属性和方法查找顺序  __mro__ 返回元组
    # print(D.mro())  # mro() 返回列表
    pass
