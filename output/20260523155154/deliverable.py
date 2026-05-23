#!/usr/bin/env python3
"""
斐波那契数列计算器

用法:
    python deliverable.py <n>

示例:
    python deliverable.py 10   →   Fibonacci(10) = 55
    python deliverable.py 100  →   Fibonacci(100) = 354224848179261915075

支持大数计算，n 最大到 1000。
"""

import sys


def fibonacci(n: int) -> int:
    """使用迭代法计算第 n 项斐波那契数，时间复杂度 O(n)，空间复杂度 O(1)。

    Fibonacci 数列定义：F(1)=1, F(2)=1, F(n)=F(n-1)+F(n-2)

    Args:
        n: 正整数，表示要计算第几项。

    Returns:
        第 n 项斐波那契数。
    """
    if n <= 2:
        return 1

    # 迭代计算，只保留最近两项
    prev, curr = 1, 1
    for _ in range(3, n + 1):
        prev, curr = curr, prev + curr

    return curr


def main() -> None:
    """主函数：解析命令行参数并输出结果。"""
    # 检查命令行参数
    if len(sys.argv) != 2:
        print("用法: python deliverable.py <n>")
        print("示例: python deliverable.py 10")
        sys.exit(1)

    # 解析并校验 n
    try:
        n = int(sys.argv[1])
    except ValueError:
        print("请输入正整数")
        sys.exit(1)

    if n <= 0:
        print("请输入正整数")
        sys.exit(1)

    # 计算并输出
    result = fibonacci(n)
    print(f"Fibonacci({n}) = {result}")


if __name__ == "__main__":
    main()
