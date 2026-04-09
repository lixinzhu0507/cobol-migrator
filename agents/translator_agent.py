"""
translator_agent.py — COBOL → Python 翻译 Agent

接收 COBOL 源代码和分析结果，将其精确翻译为符合 PEP8 规范的 Python 代码。
金融数值统一使用 decimal.Decimal，确保计算精度。
"""

import json
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.base_agent import BaseAgent
from prompts import TRANSLATOR_SYSTEM_PROMPT


class TranslatorAgent(BaseAgent):
    """
    COBOL → Python 翻译 Agent。

    将 COBOL 代码翻译为 Python，遵循以下规则：
    - 变量名从 COBOL 风格（GROSS-INCOME）转换为 Python 风格（gross_income）
    - 金融计算使用 decimal.Decimal
    - 保留原始 COBOL 变量名作为行内注释
    """

    def __init__(self):
        super().__init__(name="翻译 Agent")

    def run(self, cobol_code: str, analysis: dict) -> str:
        """
        将 COBOL 代码翻译为 Python。

        Args:
            cobol_code: 原始 COBOL 源代码
            analysis: 分析 Agent 输出的结构化分析结果

        Returns:
            翻译后的纯 Python 代码字符串（无注释，由注释 Agent 后续添加）
        """
        self.log("正在转换为 Python...")

        # 将分析结果序列化为 JSON 供 LLM 参考
        analysis_json = json.dumps(analysis, ensure_ascii=False, indent=2)

        messages = [
            {"role": "system", "content": TRANSLATOR_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    f"## COBOL 源代码\n\n```cobol\n{cobol_code}\n```\n\n"
                    f"## 代码分析结果（供参考）\n\n```json\n{analysis_json}\n```\n\n"
                    "请将上述 COBOL 代码翻译为 Python，严格遵循系统提示中的规范。"
                ),
            },
        ]

        # 非流式调用，返回完整代码
        raw = self._call(messages, max_tokens=6000)

        # 去除 LLM 可能添加的代码围栏
        python_code = self._strip_code_fences(raw)

        self.log("完成 ✓")
        return python_code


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

    test_analysis = {
        "program_name": "TAX-TEST",
        "purpose": "根据总收入和税率计算应缴税额",
        "variables": [
            {"name": "GROSS-INCOME", "type": "decimal(7,2)", "meaning": "税前总收入", "pic_clause": "PIC 9(7)V99"},
            {"name": "TAX-RATE", "type": "decimal(3,2)", "meaning": "税率百分比", "pic_clause": "PIC 9(3)V99"},
            {"name": "TAX-DUE", "type": "decimal(7,2)", "meaning": "应缴税额", "pic_clause": "PIC 9(7)V99"},
        ],
        "logic_steps": ["设置收入", "设置税率", "计算税额", "输出结果"],
        "business_rules": ["税率以百分比形式传入，需除以100转换为小数"],
        "complexity": "low",
        "estimated_lines_python": 15,
    }

    agent = TranslatorAgent()
    python_code = agent.run(test_cobol, test_analysis)
    print("\n翻译结果：")
    print(python_code)
