# 元类（继承了type类的类即为元类），元类就是‌用来创建类的类‌，默认是type类, 你可以把它理解成“类的制造工厂”: 平时你用 class 定义一个类, 背后真正干活、把这个类造出来的,就是元类, 一般底层框架设计时才使用
# class Foo(type):
#     def __init__(self, name, bases, dict, /, **kwds):
#         super().__init__(name, bases, dict, **kwds)


# 指定元类为 Foo
# class MyClass(metaclass=Foo):
#     pass


# class MySubClass(MyClass):
#     pass
