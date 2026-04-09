"""
validator_agent.py — 迁移质量验证 Agent

对比原始 COBOL 代码与翻译后的 Python 代码，评估迁移质量：
- 业务逻辑完整性检查
- 数据类型安全性评估
- 边界条件覆盖分析
- 输出置信度评分和潜在问题清单
"""

import json
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.base_agent import BaseAgent
from prompts import VALIDATOR_SYSTEM_PROMPT


class ValidatorAgent(BaseAgent):
    """
    迁移质量验证 Agent。

    对比 COBOL 源代码与翻译后的 Python 代码，
    输出结构化的质量评估报告。
    """

    def __init__(self):
        super().__init__(name="验证 Agent")

    def run(self, cobol_code: str, commented_python: str, analysis: dict) -> dict:
        """
        验证 COBOL → Python 迁移质量。

        Args:
            cobol_code: 原始 COBOL 源代码
            commented_python: 已添加注释的 Python 代码
            analysis: 分析 Agent 输出的结构化分析结果

        Returns:
            包含验证结果的字典，包括：
            - confidence_score (int): 0-100 置信度
            - logic_preserved (bool): 核心逻辑是否保留
            - potential_issues (list): 潜在问题列表
            - data_type_warnings (list): 数据类型警告
            - test_suggestions (list): 建议测试用例
            - migration_quality (str): excellent/good/fair/poor
            - summary (str): 总体评估
        """
        self.log("正在验证迁移质量...")

        analysis_json = json.dumps(analysis, ensure_ascii=False, indent=2)

        messages = [
            {"role": "system", "content": VALIDATOR_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    f"## 原始 COBOL 代码\n\n```cobol\n{cobol_code}\n```\n\n"
                    f"## 翻译后的 Python 代码\n\n```python\n{commented_python}\n```\n\n"
                    f"## 代码分析结果\n\n```json\n{analysis_json}\n```\n\n"
                    "请对比两份代码，输出迁移质量评估 JSON。"
                ),
            },
        ]

        # 非流式调用，需要完整 JSON 响应
        raw = self._call(messages, max_tokens=3000)
        result = self._extract_json(raw)

        # 打印关键验证结果
        score = result.get("confidence_score", "?")
        quality = result.get("migration_quality", "unknown")
        issues_count = len(result.get("potential_issues", []))
        self.log(
            f"置信度：{score}% | 质量评级：{quality} | 潜在问题：{issues_count} 条（详见报告）"
        )
        self.log("完成 ✓")

        return result


# ──────────────────────────────────────────────────────────────────────────────
# 独立测试入口
# ──────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    from dotenv import load_dotenv

    load_dotenv()

    test_cobol = """\
       IDENTIFICATION DIVISION.
       PROGRAM-ID. TAX-TEST.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  GROSS-INCOME    PIC 9(7)V99.
       01  TAX-RATE        PIC 9(3)V99.
       01  TAX-DUE         PIC 9(7)V99.
       PROCEDURE DIVISION.
       MAIN-PARA.
           MOVE 50000.00 TO GROSS-INCOME
           MOVE 22.00    TO TAX-RATE
           COMPUTE TAX-DUE = GROSS-INCOME * TAX-RATE / 100
           DISPLAY 'TAX DUE: ' TAX-DUE
           STOP RUN.
    """

    test_python = """\
\"\"\"
原始程序：TAX-TEST
迁移日期：2026-04-09
原始系统：IRS COBOL 遗留系统
程序用途：根据总收入和税率计算应缴税额
\"\"\"
from decimal import Decimal

def calculate_tax(gross_income: Decimal, tax_rate: Decimal) -> Decimal:
    \"\"\"
    计算应缴税额。

    Args:
        gross_income (Decimal): 税前总收入，对应 COBOL: GROSS-INCOME PIC 9(7)V99
        tax_rate (Decimal): 税率百分比，对应 COBOL: TAX-RATE PIC 9(3)V99

    Returns:
        Decimal: 应缴税额，对应 COBOL: TAX-DUE PIC 9(7)V99

    业务规则：
        - 税率以百分比传入，计算时需除以 100
    \"\"\"
    # 对应 COBOL: COMPUTE TAX-DUE = GROSS-INCOME * TAX-RATE / 100
    # 使用 Decimal 避免浮点精度问题（金融计算要求）
    tax_due = gross_income * tax_rate / Decimal('100')  # COBOL: TAX-DUE
    return tax_due

if __name__ == '__main__':
    result = calculate_tax(Decimal('50000.00'), Decimal('22.00'))
    print(f'TAX DUE: {result}')
"""

    test_analysis = {
        "program_name": "TAX-TEST",
        "purpose": "根据总收入和税率计算应缴税额",
        "complexity": "low",
        "business_rules": ["税率以百分比传入，需除以100"],
    }

    agent = ValidatorAgent()
    result = agent.run(test_cobol, test_python, test_analysis)
    print("\n验证结果：")
    print(json.dumps(result, ensure_ascii=False, indent=2))
