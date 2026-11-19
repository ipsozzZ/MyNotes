# from hello_python.logstat import log_main
from collections.abc import Callable
import decorator
import time

# from typing import Callable

def greet(name: str) -> str:
    return f"hi {name}"

def handle(f: Callable[[str], str], args: str) -> str:
    return f(args)

def get_calc() -> Callable[[str], str]:
    return 

def main() -> None:
    print("Hello from hello-python!")
    # log_main()
    print(type(greet))
    a = "ipso"
    print(type(a))
    print(greet.__name__)
    alias = greet
    print(alias("go"))
    dealF = get_calc()
    print(dealF(alias, "java"))
