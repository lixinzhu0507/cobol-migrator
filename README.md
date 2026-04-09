# COBOL Migration Agent

> 将运行了数十年的 COBOL 遗留系统自动翻译为现代 Python 代码。
> 灵感来源：[IRS IT 现代化 AI 应用场景（GAO 报告）](https://www.gao.gov/blog/inside-irs-use-artificial-intelligence)

## 项目背景

美国国税局（IRS）拥有大量运行超过 60 年的 COBOL 程序，涉及税务计算、欺诈检测、退税处理等核心业务。
GAO 报告指出，IRS 正在使用 AI 技术将这些遗留系统自动翻译成现代编程语言，帮助工程师理解和维护这些代码。

本项目模拟这一场景，构建了一个 **4 Agent 串联 Pipeline**：

```
输入 COBOL 文件
      ↓
[分析 Agent]   → 理解业务逻辑、变量含义、数据结构
      ↓
[翻译 Agent]   → COBOL → Python（逻辑完全一致）
      ↓
[注释 Agent]   → 中文 docstring、行内注释、COBOL 对应关系（流式输出）
      ↓
[验证 Agent]   → 逻辑对比、置信度评分、潜在问题清单
      ↓
输出：.py 文件 + Markdown 迁移报告
```

## 安装

```bash
cd cobol-migrator

# 安装依赖
pip install -r requirements.txt

# 配置 API Key
cp .env.example .env
# 编辑 .env，填入你的 DeepSeek API Key
```

## 使用方法

### 迁移单个文件

```bash
python main.py --file samples/tax_calc.cbl
```

### 指定输出目录

```bash
python main.py --file samples/fraud_check.cbl --output ./output
```

### 批量迁移整个目录

```bash
python main.py --dir samples/
```

### 交互模式（粘贴代码片段）

```bash
python main.py --interactive
# 粘贴 COBOL 代码后，单独输入 END 回车开始迁移
# 输入 QUIT 退出
```

## 输出文件

每次迁移生成两个文件到 `output/` 目录：

| 文件 | 内容 |
|---|---|
| `{程序名}.py` | 带完整中文注释的 Python 代码 |
| `{程序名}_report.md` | 迁移报告（变量对照表、验证结果、测试建议） |

## 示例 COBOL 文件

| 文件 | 场景 | COBOL 特性 |
|---|---|---|
| `samples/tax_calc.cbl` | 联邦个税分级税率计算（模拟 IRS Schedule X） | EVALUATE、COMPUTE、88 level |
| `samples/fraud_check.cbl` | 退税欺诈检测规则引擎（模拟 IRS AUR 系统） | EVALUATE、PERFORM、风险评分 |
| `samples/refund_process.cbl` | 退税资格判断与发放方式选择（模拟 ISRP 模块） | 嵌套 IF、SIGNED 字段、条件标志 |

## 单独测试每个 Agent

```bash
# 测试分析 Agent
python agents/analyzer_agent.py

# 测试翻译 Agent
python agents/translator_agent.py

# 测试注释 Agent（流式输出）
python agents/commenter_agent.py

# 测试验证 Agent
python agents/validator_agent.py
```

## 如何添加新的目标语言支持

目前只实现了 Python 翻译。未来添加 Java、Go 等语言支持的步骤：

1. **在 `prompts.py` 中添加新的 System Prompt**：
   ```python
   TRANSLATOR_JAVA_SYSTEM_PROMPT = """
   你是一名 COBOL → Java 翻译专家...
   """
   ```

2. **在 `agents/translator_agent.py` 中根据目标语言选择 Prompt**：
   ```python
   def run(self, cobol_code: str, analysis: dict, target: str = "python") -> str:
       if target == "java":
           system_prompt = TRANSLATOR_JAVA_SYSTEM_PROMPT
       else:
           system_prompt = TRANSLATOR_SYSTEM_PROMPT
       ...
   ```

3. **在 `main.py` 的 `--target` 参数中添加新选项**：
   ```python
   parser.add_argument("--target", choices=["python", "java", "go"], ...)
   ```

4. **更新注释 Agent 和验证 Agent** 的 Prompt，支持新语言的代码风格。

## 项目结构

```
cobol-migrator/
├── main.py                  # CLI 入口
├── pipeline.py              # 4 Agent 串联调度器
├── prompts.py               # 所有 System Prompt
├── agents/
│   ├── base_agent.py        # 基类：API 调用、流式输出、JSON 提取
│   ├── analyzer_agent.py    # 分析 Agent
│   ├── translator_agent.py  # 翻译 Agent
│   ├── commenter_agent.py   # 注释 Agent（流式）
│   └── validator_agent.py   # 验证 Agent
├── samples/
│   ├── tax_calc.cbl         # 示例：税额计算
│   ├── fraud_check.cbl      # 示例：欺诈检测
│   └── refund_process.cbl   # 示例：退税处理
├── output/                  # 输出目录（自动创建）
├── .env.example
├── requirements.txt
└── README.md
```

## 技术栈

- Python 3.11+
- DeepSeek API（通过 `openai` 库，`base_url="https://api.deepseek.com"`）
- 模型：`deepseek-chat`
- 金融计算：`decimal.Decimal`（不使用 float）
