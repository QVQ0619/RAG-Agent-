# 🚀 RAG + Agent 智能问答系统

> 基于大模型（LLM）的智能问答系统，融合本地知识库检索（RAG）与联网搜索能力，实现多工具协同的智能 Agent

------

## ✨ 项目简介

本项目构建了一个基于 LLM 的智能问答系统，结合 **RAG（检索增强生成）+ Agent 架构**，实现：

- 本地知识库问答
- 实时信息搜索增强
- 多轮对话与上下文理解

系统能够根据问题自动判断信息来源，并动态选择：

👉 本地知识库检索
 👉 或联网搜索补充

从而提升问答的准确性与时效性。

------

## 🧠 项目亮点

- 🤖 **LLM Agent 决策机制**
   基于 Prompt 设计，实现问题分类与工具路由（RAG / 搜索）
- 🔍 **RAG 知识库问答**
   基于 Elasticsearch 构建语义检索系统
- 🌐 **联网搜索增强（Tavily）**
   自动补充实时信息（新闻 / 数据 / 价格）
- 🔄 **多工具协同（Tool Orchestration）**
   LLM 自动选择工具并执行任务流程
- 💬 **多轮对话 + 上下文记忆**
   基于 session 管理实现连续对话能力
- ⚡ **流式输出（Streaming Response）**
   实时返回生成内容，提升用户体验

------

## 🏗️ 系统架构

```
用户输入（自然语言）
        ↓
      LLM（Qwen）
        ↓
   Agent 决策（问题类型判断）
        ↓
 ┌────────────────────────┐
 │ 本地知识库（RAG检索）   │
 │ Tavily联网搜索         │
 └────────────────────────┘
        ↓
信息融合 + LLM生成回答
        ↓
流式输出（Streaming）
```

------

## 🧩 核心功能

### 1️⃣ RAG 知识库问答

- 基于 Elasticsearch 构建文档索引
- 支持语义检索 + 问答生成
- 适用于保险 / 金融等领域知识

------

### 2️⃣ Agent 路由机制（核心）

系统通过 Prompt 控制 LLM：

- 判断问题是否属于知识库范围
- 判断是否需要实时信息
- 自动选择：
  - RAG 检索
  - 或 Tavily 搜索

------

### 3️⃣ 联网搜索增强

- 集成 Tavily API
- 支持：
  - 最新新闻
  - 实时数据
  - 通用知识

------

### 4️⃣ 多轮对话能力

- 基于 session 管理历史对话
- 支持上下文理解与连续提问

------

### 5️⃣ 流式响应（Streaming）

- 实时生成回答
- 提升交互体验

------

## 🛠️ 技术栈

- **LLM / Agent：** Qwen-Agent
- **检索系统：** Elasticsearch
- **搜索增强：** Tavily API
- **前端界面：** Gradio
- 核心能力：
  - RAG（Retrieval-Augmented Generation）
  - Function Calling
  - Tool Orchestration
  - Prompt Engineering

------

## ⚡ 快速开始

------

### 配置环境变量

创建 `.env` 文件：

```
DASHSCOPE_API_KEY=your_qwen_api_key
TAVILY_API_KEY=your_tavily_key
ELASTICSEARCH_PASSWORD=your_password
```