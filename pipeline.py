"""
pipeline.py — 4 Agent 串联迁移 Pipeline

按顺序调度分析、翻译、注释、验证四个 Agent，
将 COBOL 代码完整迁移为带注释的 Python 文件，并生成 Markdown 迁移报告。
"""

import os
import json
from datetime import date
from pathlib import Path

from agents.analyzer_agent import AnalyzerAgent
from agents.translator_agent import TranslatorAgent
from agents.commenter_agent import CommenterAgent
from agents.validator_agent import ValidatorAgent


class MigrationPipeline:
    """
    COBOL → Python 迁移 Pipeline。

    串联调用 4 个专业 Agent，完成从 COBOL 到 Python 的全自动迁移：
    1. 分析 Agent：理解业务逻辑
    2. 翻译 Agent：代码转换
    3. 注释 Agent：添加中文文档（流式）
    4. 验证 Agent：质量评估
    """

    def __init__(self):
        """初始化所有 Agent。"""
        self.analyzer = AnalyzerAgent()
        self.translator = TranslatorAgent()
        self.commenter = CommenterAgent()
        self.validator = ValidatorAgent()

    def run(self, cobol_code: str, filename: str = "unknown") -> dict:
        """
        执行完整的迁移 Pipeline。

        Args:
            cobol_code: 原始 COBOL 源代码
            filename: 原始文件名（不含扩展名），用于生成输出文件名

        Returns:
            包含所有迁移结果的字典：
            {
                "filename": str,
                "python_code": str,        # 带注释的 Python 代码
                "report_md": str,          # Markdown 迁移报告
                "analysis": dict,          # 分析结果
                "validation": dict,        # 验证结果
            }
        """
        print()  # 空行分隔

        # ── 步骤 1：分析 ─────────────────────────────────────────────────────
        analysis = self.analyzer.run(cobol_code)

        # ── 步骤 2：翻译 ─────────────────────────────────────────────────────
        print()
        python_code = self.translator.run(cobol_code, analysis)

        # ── 步骤 3：注释（流式输出）────────────────────────────────────────
        print()
        commented_code = self.commenter.run(python_code, analysis)

        # ── 步骤 4：验证 ─────────────────────────────────────────────────────
        print()
        validation = self.validator.run(cobol_code, commented_code, analysis)

        # ── 步骤 5：生成报告 ─────────────────────────────────────────────────
        result = self._generate_report(analysis, commented_code, validation, filename)
        return result

    def _generate_report(
        self,
        analysis: dict,
        commented_code: str,
        validation: dict,
        filename: str,
    ) -> dict:
        """
        生成结构化迁移结果，包含 Python 代码和 Markdown 报告。

        Args:
            analysis: 分析 Agent 的输出
            commented_code: 带注释的 Python 代码
            validation: 验证 Agent 的输出
            filename: 原始文件名（不含扩展名）

        Returns:
            包含 python_code 和 report_md 的字典
        """
        today = date.today().strftime("%Y-%m-%d")
        program_name = analysis.get("program_name", filename.upper())

        # ── 生成变量对照表 Markdown ──────────────────────────────────────────
        variables = analysis.get("variables", [])
        var_table_rows = []
        for v in variables:
            cobol_name = v.get("name", "")
            python_name = cobol_name.lower().replace("-", "_")
            meaning = v.get("meaning", "")
            type_info = v.get("type", "")
            pic = v.get("pic_clause", "")
            var_table_rows.append(
                f"| `{cobol_name}` | `{python_name}` | {pic} | {type_info} | {meaning} |"
            )
        var_table = "\n".join(var_table_rows) if var_table_rows else "| — | — | — | — | — |"

        # ── 生成潜在问题列表 ─────────────────────────────────────────────────
        issues = validation.get("potential_issues", [])
        issues_md = "\n".join(f"- {i}" for i in issues) if issues else "- 无"

        # ── 生成数据类型警告 ─────────────────────────────────────────────────
        warnings = validation.get("data_type_warnings", [])
        warnings_md = "\n".join(f"- {w}" for w in warnings) if warnings else "- 无"

        # ── 生成测试建议 ─────────────────────────────────────────────────────
        test_sugg = validation.get("test_suggestions", [])
        test_md = "\n".join(f"- [ ] {t}" for t in test_sugg) if test_sugg else "- [ ] 待补充"

        # ── 生成业务规则列表 ─────────────────────────────────────────────────
        rules = analysis.get("business_rules", [])
        rules_md = "\n".join(f"- {r}" for r in rules) if rules else "- 无"

        # ── 生成逻辑步骤列表 ─────────────────────────────────────────────────
        steps = analysis.get("logic_steps", [])
        steps_md = "\n".join(f"{i+1}. {s}" for i, s in enumerate(steps)) if steps else "1. 无"

        # ── 组装 Markdown 报告 ────────────────────────────────────────────────
        confidence = validation.get("confidence_score", "?")
        quality = validation.get("migration_quality", "unknown")
        logic_ok = "✅ 是" if validation.get("logic_preserved", False) else "❌ 否"
        summary = validation.get("summary", "")

        report_md = f"""# COBOL 迁移报告：{program_name}

> 迁移日期：{today}
> 原始系统：IRS COBOL 遗留系统
> 迁移工具：COBOL Migration Agent（基于 DeepSeek AI）

---

## 原始程序信息

| 字段 | 值 |
|---|---|
| 程序名称 | `{program_name}` |
| 复杂度 | {analysis.get('complexity', '未知')} |
| 预计 Python 行数 | {analysis.get('estimated_lines_python', '?')} |
| 使用的 COBOL 特性 | {', '.join(analysis.get('cobol_features_used', ['—']))} |

## 业务逻辑说明

**程序用途：** {analysis.get('purpose', '未知')}

### 处理步骤

{steps_md}

### 业务规则

{rules_md}

---

## 变量对照表

| COBOL 变量名 | Python 变量名 | PIC 子句 | 数据类型 | 业务含义 |
|---|---|---|---|---|
{var_table}

---

## 验证结果

| 指标 | 结果 |
|---|---|
| 置信度评分 | **{confidence}%** |
| 质量评级 | **{quality}** |
| 核心逻辑保留 | {logic_ok} |

### 总体评估

{summary}

### 潜在问题

{issues_md}

### 数据类型警告

{warnings_md}

---

## 建议的测试用例

{test_md}

---

*本报告由 COBOL Migration Agent 自动生成。建议在生产部署前进行人工审查。*
"""

        return {
            "filename": filename,
            "python_code": commented_code,
            "report_md": report_md,
            "analysis": analysis,
            "validation": validation,
        }

    def write_outputs(
        self, result: dict, output_dir: str = "./output"
    ) -> tuple[str, str]:
        """
        将迁移结果写入输出目录。

        Args:
            result: pipeline.run() 的返回值
            output_dir: 输出目录路径（不存在时自动创建）

        Returns:
            (python_file_path, report_file_path) 两个输出文件的绝对路径
        """
        out_path = Path(output_dir)
        out_path.mkdir(parents=True, exist_ok=True)

        filename = result["filename"]
        py_file = out_path / f"{filename}.py"
        report_file = out_path / f"{filename}_report.md"

        py_file.write_text(result["python_code"], encoding="utf-8")
        report_file.write_text(result["report_md"], encoding="utf-8")

        return str(py_file.resolve()), str(report_file.resolve())
