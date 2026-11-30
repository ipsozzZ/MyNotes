# 元类（继承了type类的类即为元类），元类就是‌用来创建类的类‌，默认是type类, 你可以把它理解成“类的制造工厂”: 平时你用 class 定义一个类, 背后真正干活、把这个类造出来的,就是元类, 一般底层框架设计时才使用
# class Foo(type):
#     def __init__(self, name, bases, dict, /, **kwds):
#         super().__init__(name, bases, dict, **kwds)


# 指定元类为 Foo
# class MyClass(metaclass=Foo):
#     pass


# class MySubClass(MyClass):
#     pass


# __new__ 方法与 __init__ 方法
# ‌__new__负责创建实例，__init__负责初始化实例‌，两者在对象实例化时先后执行，缺一不可。
# 执行顺序‌：__new__ 先于 __init__ 执行。__new__ 创建并返回实例，只有返回当前类的实例时，__init__ 才会被调用。
# ‌参数不同‌：__new__ 第一个参数是 cls（类本身），__init__ 第一个参数是 self（已创建的实例）。
# ‌返回值‌：__new__ 必须返回实例对象；__init__ 必须返回 None，否则抛 TypeError。
# 方法类型‌：__new__ 是静态方法（隐式），__init__ 是实例方法。‌
# 可变默认参数‌：在 __init__ 中不要用 def __init__(self, toys=[])，所有实例会共享同一个列表，应改为 toys=None 并在函数体内判断。‌


# 当执行 obj = MyClass(arg) 时，Python 内部按以下顺序处理：调用 MyClass.__new__(MyClass, arg)，创建实例并返回它。若 __new__ 返回了 MyClass 的实例，则自动调用 instance.__init__(arg) 初始化属性。若 __new__ 返回其他类型或 None，__init__ 不会被调用。‌
# 注意：__new__ 中必须用 super().__new__(cls) 创建对象，不能直接返回 cls() 或自身，否则会无限递归。‌

# 需要重写__new__的常见场景：
# 1.实现单例模式‌：控制类只实例化一次，后续调用都返回同一个对象。
# 2.继承不可变类型：如继承 int、str、tuple，这些类型在 __init__ 中无法修改，必须在 __new__ 中完成值构造。
# 3.工厂式动态返回：根据参数动态决定返回哪个类的实例。
# 与元类协作：元类的 __call__ 控制着 __new__ 和 __init__ 的调用流程，重写元类时需理解这一层。‌

#  单例
from typing import Any, Self


class MyClass:
    _instance = None

    def __new__(cls, *args, **kwargs) -> Self:
        if cls._instance is None:
            cls._instance = super().__new__(cls, *args, **kwargs)
        return cls._instance

    def __init__(self, name: str) -> None:
        self.name = name
        print(self.name)


# 继承不可变类型
class MyInt(int):
    def __new__(cls, value: int) -> Self:
        # 1.数据检验与预处理
        if not isinstance(value, int):
            raise TypeError("Value must be an integer")
        if value <= 0:
            raise ValueError("Value must be positive")

        # 2.调用父类的__new__创建实例
        instance = super().__new__(cls, value)

        return instance

    def __init__(self, value: int) -> None:
        # 3.初始化额外属性（如果需要）
        # 注意：此时self的值已经由__new__确定，无法再修改self本身
        print(f"Created MyInt: {self}")
        self.source = "user input"
        self.name = "my int"


# 工厂模式
class Button:
    def __init__(self, type_name: str, value: str) -> None:
        self.value = value
        print(f"Init {type(self).__name__} with value: {value}")

    def __new__(cls, type_name: str, value: str) -> Any:
        # 2. 根据参数查找具体子类
        target_cls: Any
        match type_name:
            case "windows":
                target_cls = WindowsButton
            case "macos":
                target_cls = MacButton
            case "linux":
                target_cls = LinuxButton

        if target_cls is None:
            raise ValueError(f"Unsupported platform: {type_name}")

        # 3. 调用具体子类的 __new__ 创建实例
        # 注意：这里必须调用 target_class 的 __new__，而不是 cls 的
        instance = super(Button, target_cls).__new__(target_cls, type_name, value)
        return instance

    def render(self) -> str:
        raise NotImplementedError("Subclasses must implement render()")


class WindowsButton(Button):
    def render(self) -> str:
        return "Rendering Windows Style Button"


class MacButton(Button):
    def render(self) -> str:
        return "Rendering Mac Style Button"


class LinuxButton(Button):
    def render(self) -> str:
        return "Rendering Linux Style Button"


def test_my_class() -> None:
    # mc1 = MyClass("ipso")
    # mc2 = MyClass("gqm")
    # mc1.name = "py"
    # print(mc1.name)
    # print(mc2.name)
    # print(mc2 is mc1)

    # mi1 = MyInt(5)
    # print(mi1)
    # print(mi1.source)
    # print(mi1+2)

    win_btn = Button("windows", 100)
    mac_btn = Button("macos", 200)

    print(type(win_btn))  # <class '__main__.WindowsButton'>
    print(win_btn.render())  # Rendering Windows Style Button

    print(type(mac_btn))  # <class '__main__.MacButton'>
    print(mac_btn.render())  # Rendering Mac Style Button
