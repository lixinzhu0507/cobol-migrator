"""
base_agent.py — 所有 Agent 的基类

提供统一的 DeepSeek API 调用、流式输出、JSON 提取和日志打印功能。
所有具体 Agent 均继承此类。
"""

import json
import os
import re
import sys
from abc import ABC, abstractmethod

from openai import OpenAI


class BaseAgent(ABC):
    """所有迁移 Agent 的抽象基类。"""

    # 默认使用的模型
    DEFAULT_MODEL = "deepseek-chat"

    def __init__(self, name: str):
        """
        初始化 Agent，创建 DeepSeek API 客户端。

        Args:
            name: Agent 名称，用于日志前缀显示
        """
        self.name = name
        api_key = os.environ.get("DEEPSEEK_API_KEY")
        if not api_key:
            raise EnvironmentError(
                "未找到 DEEPSEEK_API_KEY 环境变量，请在 .env 文件中配置。"
            )
        self.client = OpenAI(
            api_key=api_key,
            base_url="https://api.deepseek.com",
        )
        # Windows 平台 UTF-8 输出修复
        if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
            try:
                sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass

    def log(self, msg: str) -> None:
        """打印带 Agent 名称前缀的日志。"""
        print(f"[{self.name}] {msg}", flush=True)

    def _call(self, messages: list[dict], max_tokens: int = 4096) -> str:
        """
        非流式调用 DeepSeek API，返回完整响应文本。

        Args:
            messages: OpenAI 格式的消息列表
            max_tokens: 最大生成 token 数

        Returns:
            模型返回的文本内容
        """
        response = self.client.chat.completions.create(
            model=self.DEFAULT_MODEL,
            messages=messages,
            max_tokens=max_tokens,
            stream=False,
        )
        return response.choices[0].message.content or ""

    def _stream(self, messages: list[dict], max_tokens: int = 8192):
        """
        流式调用 DeepSeek API，逐块 yield 文本内容。

        Args:
            messages: OpenAI 格式的消息列表
            max_tokens: 最大生成 token 数

        Yields:
            每个流式文本块
        """
        stream = self.client.chat.completions.create(
            model=self.DEFAULT_MODEL,
            messages=messages,
            max_tokens=max_tokens,
            stream=True,
        )
        for chunk in stream:
            delta = chunk.choices[0].delta
            if delta and delta.content:
                yield delta.content

    def _extract_json(self, text: str) -> dict | list:
        """
        从 LLM 响应中提取 JSON，自动去除 markdown 代码围栏。

        Args:
            text: LLM 返回的原始文本（可能包含 ```json ... ``` 围栏）

        Returns:
            解析后的 Python 对象（dict 或 list）

        Raises:
            ValueError: JSON 解析失败时抛出，附带原始文本
        """
        # 去除 ```json ... ``` 或 ``` ... ``` 代码围栏
        cleaned = re.sub(r"```(?:json)?\s*", "", text).replace("```", "").strip()
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as e:
            raise ValueError(
                f"JSON 解析失败: {e}\n原始响应:\n{text[:500]}"
            ) from e

    def _strip_code_fences(self, text: str) -> str:
        """
        去除 LLM 返回的 Python 代码块围栏（```python ... ```）。

        Args:
            text: 可能包含代码围栏的文本

        Returns:
            纯代码字符串
        """
        # 匹配 ```python 或 ``` 开头的代码块
        match = re.search(r"```(?:python)?\s*\n(.*?)```", text, re.DOTALL)
        if match:
            return match.group(1).strip()
        # 没有围栏则直接去除首尾空白
        return text.strip()

    @abstractmethod
    def run(self, *args, **kwargs):
        """子类必须实现的主入口方法。"""
        raise NotImplementedError
