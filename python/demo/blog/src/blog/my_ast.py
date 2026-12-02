import ast

# ast

def test_my_ast() -> None:

    # ast 抽象语法树
    tree = ast.parse("a = 6; x=a+2; print(x)")  # 生成ast
    print(ast.dump(tree, indent=2))
    code = compile(tree, "<ast>", "exec")  # ast -> 符号表 -> 生成字节码
    exec(code)  # 执行字节码
