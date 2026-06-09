# Personal Agent 学习项目

这是一个用来学习 Agent 开发的本地项目和静态学习网站。新版首页是一个 **Agent 开发学习控制台**：你可以按阶段筛选知识点，打开模块工作台，查看概念、前置知识、学习路径、精选资源、动手练习和验收标准。

公网地址：

```text
https://linghunwang54-droid.github.io/personal-agent/
```

## 本地预览学习网站

在项目目录运行：

```powershell
cd "C:\Users\lll\Documents\New project\personal-agent"
python -m http.server 8765
```

然后打开：

```text
http://localhost:8765/index.html
```

如果本机的 `python` 命令不可用，可以改用 Codex bundled Python：

```powershell
& "C:\Users\lll\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" -m http.server 8765
```

## 网站内容

学习控制台覆盖 14 个 Agent 开发模块：

- Agent 基础概念
- Prompt / Context Engineering
- Tool Calling
- RAG 检索增强生成
- OpenAI Agents SDK
- Memory 记忆系统
- LangChain
- LangGraph
- n8n 自动化
- MCP 工具协议
- Multi-agent 多 Agent
- Evaluation / Observability
- Security / Guardrails
- 产品化部署

页面会把模块状态保存到当前浏览器的 `localStorage`。刷新页面后，`未开始`、`学习中`、`已完成` 的状态会保留。

## 本地 Agent 练习

这个仓库也包含一个简单的本地个人助理 Agent 练习程序。无 API Key 时可以先跑本地模式，练习工具调用、待办、计算和笔记搜索流程：

```powershell
python run.py --local
```

也可以只问一句：

```powershell
python run.py --local --once "计算 128 * 37 + 99"
python run.py --local --once "帮我添加一个待办：周六复习 tool calling"
python run.py --local --once "列出我的待办"
python run.py --local --once "根据 notes，总结我这周学了什么"
```

## OpenAI Agents SDK 模式

设置 API Key 后，不加 `--local` 会尝试使用 OpenAI Agents SDK：

```powershell
$env:OPENAI_API_KEY="你的 API Key"
python run.py
```

相关资料：

- Agents SDK Quickstart: https://openai.github.io/openai-agents-python/quickstart/
- Agents SDK Agents: https://openai.github.io/openai-agents-python/agents/
- OpenAI Agents Guide: https://platform.openai.com/docs/guides/agents
- Function Calling: https://platform.openai.com/docs/guides/function-calling

## 项目结构

```text
personal-agent/
  index.html          # Agent 开发学习控制台
  DEPLOY.md           # GitHub Pages 发布说明
  src/personal_agent/
    cli.py            # 命令行入口
    local_agent.py    # 无 API Key 的本地练习模式
    agent_sdk_app.py  # OpenAI Agents SDK 模式
    tools.py          # get_now/calculate/add_todo/list_todos/search_notes
    logger.py         # JSONL 日志
  data/todos.json     # 待办存储
  notes/              # 本地笔记
  logs/               # 运行后生成 agent-events.jsonl
  tests/              # pytest 测试
```

## 测试

```powershell
pytest
```

如果系统 Python 不可用：

```powershell
& "C:\Users\lll\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" -m pytest
```

## 公网发布

本项目推荐用 GitHub Pages 发布静态网站。详细步骤见 [DEPLOY.md](DEPLOY.md)。
