"""
main.py — COBOL Migration Agent CLI 入口

支持四种运行模式：
  --file    迁移单个 .cbl 文件
  --dir     批量迁移整个目录中的所有 .cbl 文件
  --interactive  交互模式，粘贴 COBOL 代码后迁移
  （无参数）默认进入交互模式

参考场景：IRS IT 现代化 AI 应用（GAO 报告）
"""

import argparse
import os
import sys
from pathlib import Path


def _setup_utf8():
    """Windows 平台 UTF-8 输出修复。"""
    if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def _print_banner():
    """打印启动横幅。"""
    print("=" * 44)
    print("   COBOL -> Python 迁移 Agent")
    print("   参考：IRS IT 现代化 AI 应用场景")
    print("=" * 44)
    print()


def _check_api_key():
    """检查 DEEPSEEK_API_KEY 环境变量，缺失则退出。"""
    if not os.environ.get("DEEPSEEK_API_KEY"):
        print("错误：未找到 DEEPSEEK_API_KEY 环境变量。")
        print("请复制 .env.example 为 .env 并填入你的 API Key。")
        sys.exit(1)


def _migrate_file(cobol_path: Path, output_dir: str, target: str) -> None:
    """
    迁移单个 COBOL 文件。

    Args:
        cobol_path: COBOL 文件路径
        output_dir: 输出目录
        target: 目标语言（目前只支持 python）
    """
    if target != "python":
        print(f"提示：目标语言 '{target}' 暂未支持，当前只实现了 Python 迁移。")
        print("如需添加新语言支持，请参考 README.md 中的扩展指南。")
        return

    if not cobol_path.exists():
        print(f"错误：文件不存在：{cobol_path}")
        return

    cobol_code = cobol_path.read_text(encoding="utf-8", errors="replace")
    filename = cobol_path.stem  # 文件名不含扩展名

    print(f"正在迁移：{cobol_path.name}")

    from pipeline import MigrationPipeline

    pipeline = MigrationPipeline()
    result = pipeline.run(cobol_code, filename=filename)
    py_path, report_path = pipeline.write_outputs(result, output_dir)

    print()
    print("=" * 44)
    print("迁移完成！")
    print(f"Python 文件：{py_path}")
    print(f"迁移报告：{report_path}")
    print("=" * 44)
    print()


def _migrate_dir(dir_path: Path, output_dir: str, target: str) -> None:
    """
    批量迁移目录中所有 .cbl 文件。

    Args:
        dir_path: 包含 .cbl 文件的目录
        output_dir: 输出目录
        target: 目标语言
    """
    cbl_files = list(dir_path.glob("*.cbl")) + list(dir_path.glob("*.CBL"))

    if not cbl_files:
        print(f"错误：目录 {dir_path} 中没有找到 .cbl 文件。")
        return

    print(f"找到 {len(cbl_files)} 个 COBOL 文件，开始批量迁移...\n")

    success = 0
    failed = 0
    for i, cbl_file in enumerate(cbl_files, 1):
        print(f"[{i}/{len(cbl_files)}] {cbl_file.name}")
        try:
            _migrate_file(cbl_file, output_dir, target)
            success += 1
        except Exception as e:
            print(f"  [失败] 迁移失败：{e}")
            failed += 1
        print()

    print("=" * 44)
    print(f"批量迁移完成：成功 {success} 个，失败 {failed} 个")
    print(f"输出目录：{os.path.abspath(output_dir)}")
    print("=" * 44)


def _interactive_mode(output_dir: str, target: str) -> None:
    """
    交互模式：用户粘贴 COBOL 代码后执行迁移。

    输入 END（单独一行）表示输入结束，输入 QUIT 退出程序。
    """
    print("交互模式已启动。")
    print("粘贴 COBOL 代码后，在新的一行输入 END 并回车以开始迁移。")
    print("输入 QUIT 退出程序。")
    print()

    session = 0
    while True:
        session += 1
        print(f"--- 第 {session} 次迁移 ---")
        print("请粘贴 COBOL 代码（输入 END 结束，QUIT 退出）：")

        lines = []
        while True:
            try:
                line = input()
            except EOFError:
                print("\n检测到 EOF，退出程序。")
                return

            if line.strip().upper() == "QUIT":
                print("退出交互模式。")
                return
            if line.strip().upper() == "END":
                break
            lines.append(line)

        if not lines:
            print("未检测到代码输入，请重试。")
            continue

        cobol_code = "\n".join(lines)
        filename = f"interactive_{session}"

        try:
            from pipeline import MigrationPipeline

            pipeline = MigrationPipeline()
            result = pipeline.run(cobol_code, filename=filename)
            py_path, report_path = pipeline.write_outputs(result, output_dir)

            print()
            print("=" * 44)
            print("迁移完成！")
            print(f"Python 文件：{py_path}")
            print(f"迁移报告：{report_path}")
            print("=" * 44)
        except Exception as e:
            print(f"迁移失败：{e}")

        print()
        print("继续迁移下一段代码，或输入 QUIT 退出。")
        print()


def main():
    _setup_utf8()

    # 加载 .env 文件（如果存在）
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass  # dotenv 未安装时忽略

    parser = argparse.ArgumentParser(
        prog="cobol-migrator",
        description="COBOL -> Python 迁移 Agent（参考 IRS IT 现代化 AI 应用场景）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例：
  python main.py --file samples/tax_calc.cbl
  python main.py --file samples/fraud_check.cbl --output ./output
  python main.py --dir samples/
  python main.py --interactive
  python main.py --file samples/tax_calc.cbl --target python
        """,
    )

    # 互斥的运行模式
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        "--file",
        metavar="PATH",
        type=str,
        help="迁移单个 .cbl 文件",
    )
    mode_group.add_argument(
        "--dir",
        metavar="PATH",
        type=str,
        help="批量迁移目录中所有 .cbl 文件",
    )
    mode_group.add_argument(
        "--interactive",
        action="store_true",
        help="交互模式：粘贴 COBOL 代码进行迁移",
    )

    # 通用选项
    parser.add_argument(
        "--output",
        metavar="DIR",
        type=str,
        default="./output",
        help="输出目录（默认：./output）",
    )
    parser.add_argument(
        "--target",
        metavar="LANG",
        type=str,
        default="python",
        choices=["python"],  # 未来可扩展：java, go, etc.
        help="目标编程语言（目前只支持 python，默认：python）",
    )

    args = parser.parse_args()

    _print_banner()
    _check_api_key()

    # 根据参数选择运行模式
    if args.file:
        _migrate_file(Path(args.file), args.output, args.target)

    elif args.dir:
        dir_path = Path(args.dir)
        if not dir_path.is_dir():
            print(f"错误：路径不是目录：{args.dir}")
            sys.exit(1)
        _migrate_dir(dir_path, args.output, args.target)

    else:
        # --interactive 或无参数都进入交互模式
        _interactive_mode(args.output, args.target)


if __name__ == "__main__":
    main()
