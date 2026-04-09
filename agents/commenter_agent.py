"""
commenter_agent.py — Python 代码注释 Agent

为翻译后的 Python 代码添加完整的中文文档：
- 文件头注释（原始程序名、迁移日期、用途）
- 每个函数的中文 docstring（参数、返回值、业务规则）
- 关键逻辑行的行内注释
- 与原 COBOL 代码的对应关系注释
支持流式输出，实时显示生成进度。
"""

import json
import sys
import os
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.base_agent import BaseAgent
from prompts import COMMENTER_SYSTEM_PROMPT


class CommenterAgent(BaseAgent):
    """
    Python 代码注释 Agent（流式输出）。

    接收翻译后的 Python 代码和分析结果，为代码添加完整的中文注释。
    使用流式输出实时显示生成内容。
    """

    def __init__(self):
        super().__init__(name="注释 Agent")

    def run(self, python_code: str, analysis: dict) -> str:
        """
        为 Python 代码添加中文注释（流式输出）。

        Args:
            python_code: 翻译后的 Python 代码（无注释版本）
            analysis: 分析 Agent 输出的结构化分析结果

        Returns:
            添加了完整中文注释的 Python 代码字符串
        """
        self.log("正在添加中文注释...")

        analysis_json = json.dumps(analysis, ensure_ascii=False, indent=2)
        today = date.today().strftime("%Y-%m-%d")

        messages = [
            {"role": "system", "content": COMMENTER_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    f"## 待注释的 Python 代码\n\n```python\n{python_code}\n```\n\n"
                    f"## COBOL 分析结果（用于生成准确注释）\n\n```json\n{analysis_json}\n```\n\n"
                    f"今天的日期是：{today}\n\n"
                    "请为上述 Python 代码添加完整的中文注释，"
                    "严格按照系统提示中的格式要求输出带注释的完整代码。"
                ),
            },
        ]

        # 流式输出，实时显示注释生成过程
        chunks = []
        print(f"[{self.name}] ", end="", flush=True)

        for chunk in self._stream(messages, max_tokens=8192):
            print(chunk, end="", flush=True)
            chunks.append(chunk)

        print()  # 换行
        full_text = "".join(chunks)

        # 去除可能的代码围栏
        commented_code = self._strip_code_fences(full_text)

        self.log("完成 ✓")
        return commented_code


# ──────────────────────────────────────────────────────────────────────────────
# 独立测试入口
# ──────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    from dotenv import load_dotenv

    load_dotenv()

    test_python = """\
from decimal import Decimal

def calculate_tax(gross_income: Decimal, tax_rate: Decimal) -> Decimal:
    tax_due = gross_income * tax_rate / Decimal('100')  # COBOL: COMPUTE TAX-DUE
    return tax_due

if __name__ == '__main__':
    result = calculate_tax(Decimal('50000.00'), Decimal('22.00'))
    print(f'TAX DUE: {result}')
"""

    test_analysis = {
        "program_name": "TAX-TEST",
        "purpose": "根据总收入和税率计算应缴税额",
        "variables": [
            {"name": "GROSS-INCOME", "type": "decimal(7,2)", "meaning": "税前总收入", "pic_clause": "PIC 9(7)V99"},
            {"name": "TAX-RATE", "type": "decimal(3,2)", "meaning": "税率百分比", "pic_clause": "PIC 9(3)V99"},
        ],
        "business_rules": ["税率以百分比传入，需除以100"],
        "complexity": "low",
    }

    agent = CommenterAgent()
    commented = agent.run(test_python, test_analysis)
    print("\n\n最终带注释代码：")
    print("─" * 60)
    print(commented)
