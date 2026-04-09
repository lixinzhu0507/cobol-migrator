"""
analyzer_agent.py — COBOL 代码分析 Agent

负责解读 COBOL 源代码的业务逻辑、变量含义、数据结构和处理步骤。
输出结构化 JSON，供后续翻译 Agent 使用。
"""

import json
import sys
import os

# 支持直接运行此文件（单独测试）
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.base_agent import BaseAgent
from prompts import ANALYZER_SYSTEM_PROMPT


class AnalyzerAgent(BaseAgent):
    """
    COBOL 分析 Agent。

    接收原始 COBOL 代码，通过 LLM 解读其业务逻辑，
    输出结构化的分析结果 JSON。
    """

    def __init__(self):
        super().__init__(name="分析 Agent")

    def run(self, cobol_code: str) -> dict:
        """
        分析 COBOL 代码，提取业务逻辑和数据结构。

        Args:
            cobol_code: 原始 COBOL 源代码字符串

        Returns:
            包含程序分析结果的字典，结构见 prompts.ANALYZER_SYSTEM_PROMPT
        """
        self.log("正在解读 COBOL 业务逻辑...")

        messages = [
            {"role": "system", "content": ANALYZER_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"请分析以下 COBOL 代码：\n\n```cobol\n{cobol_code}\n```",
            },
        ]

        # 非流式调用，需要完整 JSON 响应
        raw = self._call(messages, max_tokens=4096)

        # 解析 JSON
        result = self._extract_json(raw)

        program_name = result.get("program_name", "UNKNOWN")
        complexity = result.get("complexity", "unknown")
        est_lines = result.get("estimated_lines_python", "?")
        self.log(
            f"程序：{program_name} | 复杂度：{complexity} | 预计 Python 行数：{est_lines}"
        )
        self.log("完成 ✓")

        return result


# ──────────────────────────────────────────────────────────────────────────────
# 独立测试入口
# ──────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    from dotenv import load_dotenv

    load_dotenv()

    # 最小 COBOL 片段用于测试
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

    agent = AnalyzerAgent()
    result = agent.run(test_cobol)
    print("\n分析结果：")
    print(json.dumps(result, ensure_ascii=False, indent=2))
