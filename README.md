<!-- SchemaPilot README - Multi-language -->

[![简体中文](https://img.shields.io/badge/简体中文-点击查看-blue)](#-简体中文)
[![繁體中文](https://img.shields.io/badge/繁體中文-點擊查看-green)](#-繁體中文)
[![English](https://img.shields.io/badge/English-Click%20View-orange)](#-english)

---

<a id="-简体中文"></a>

## 🔍 SchemaPilot - 轻量级数据库 Schema 漂移检测与智能迁移引擎

> 🛡️ **零依赖** | 🗄️ **多数据库** | 📊 **DAG 迁移图** | 🖥️ **TUI 仪表盘** | 💯 **健康评分**

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.8+-blue.svg" alt="Python 3.8+">
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="MIT License">
  <img src="https://img.shields.io/badge/Zero_Dependencies-✓-brightgreen.svg" alt="Zero Dependencies">
  <img src="https://img.shields.io/badge/SQLite-✓-blue.svg" alt="SQLite">
  <img src="https://img.shields.io/badge/MySQL-✓-orange.svg" alt="MySQL">
  <img src="https://img.shields.io/badge/PostgreSQL-✓-purple.svg" alt="PostgreSQL">
</p>

---

### 🎉 项目介绍

**SchemaPilot** 是一款轻量级的数据库 Schema 漂移检测与智能迁移引擎，帮助开发者在部署前发现 ORM 模型定义与实际数据库之间的结构差异。

**💡 解决的痛点：**
- 🤯 数据库 Schema 与代码模型不一致，部署后才发现问题？
- 😱 手动对比 Schema 变更费时费力，容易遗漏？
- 📉 缺乏对 Schema 健康状况的量化评估？
- 🔄 迁移 SQL 的执行顺序难以管理？

**✨ 自研差异化亮点：**
- 🗄️ **多数据库支持** — 同时支持 SQLite、MySQL、PostgreSQL，而 Stripe 的 pg-schema-diff 仅支持 PostgreSQL
- 📊 **DAG 迁移图** — 将迁移视为有向无环图，自动计算依赖顺序，避免执行冲突
- 💯 **健康评分系统** — 量化 Schema 健康状况（0-100分），一目了然
- 🖥️ **TUI 仪表盘** — 终端内直观展示 Schema 概览、漂移详情、健康评分
- 🔍 **6 种漂移类型** — 表增删、列增删改、索引增删、外键增删，全面覆盖
- 📦 **零依赖** — 核心功能无需安装任何第三方包，开箱即用

---

### ✨ 核心特性

| 特性 | 描述 |
|------|------|
| 📸 **Schema 快照** | 一键捕获数据库完整 Schema，支持标签标记 |
| 🔍 **漂移检测** | 智能对比两个快照，发现表/列/索引/外键的增删改 |
| 📊 **DAG 迁移图** | 自动生成依赖有序的迁移 SQL，支持拓扑排序 |
| 💯 **健康评分** | 基于漂移严重程度计算 Schema 健康分数（A-F 等级） |
| 🖥️ **TUI 仪表盘** | 终端内可视化展示 Schema 概览与漂移状态 |
| 📋 **迁移历史** | 完整记录所有快照、检测、迁移操作历史 |
| 📄 **多格式输出** | 支持表格、JSON、YAML、SQL 四种输出格式 |
| 🗄️ **多数据库** | SQLite（内置）、MySQL、PostgreSQL 全覆盖 |
| 🔧 **零依赖** | 核心功能仅需 Python 标准库，无需安装第三方包 |

---

### 🚀 快速开始

#### 环境要求

- 🐍 Python 3.8+
- 📦 pip（Python 包管理器）

#### 安装

```bash
# 从 PyPI 安装（推荐）
pip install schemapilot

# 或从源码安装
git clone https://github.com/gitstq/SchemaPilot.git
cd SchemaPilot
pip install -e .
```

#### 一键运行

```bash
# 1️⃣ 初始化配置
schemapilot init --db sqlite:///your_database.db

# 2️⃣ 捕获 Schema 快照
schemapilot snapshot --label "v1.0-baseline"

# 3️⃣ 检测 Schema 漂移
schemapilot diff

# 4️⃣ 查看健康评分
schemapilot health

# 5️⃣ 生成迁移 SQL
schemapilot generate

# 6️⃣ 启动 TUI 仪表盘
schemapilot dashboard
```

---

### 📖 详细使用指南

#### 初始化配置

```bash
# SQLite 数据库
schemapilot init --db sqlite:///myapp.db

# MySQL 数据库（需安装 pymysql）
schemapilot init --db "mysql://user:pass@localhost:3306/mydb"

# PostgreSQL 数据库（需安装 psycopg2）
schemapilot init --db "postgresql://user:pass@localhost:5432/mydb"
```

#### Schema 快照管理

```bash
# 捕获当前 Schema 快照
schemapilot snapshot

# 带标签的快照
schemapilot snapshot --label "before-migration"

# 指定输出文件
schemapilot snapshot --output custom_snapshot.json
```

#### 漂移检测

```bash
# 对比最新快照与当前数据库
schemapilot diff

# 对比两个指定快照
schemapilot diff --baseline snapshot1.json --target snapshot2.json

# JSON 格式输出
schemapilot diff --format json

# 保存报告到文件
schemapilot diff --output drift_report.json
```

#### 迁移 SQL 生成

```bash
# 自动生成迁移 SQL
schemapilot generate

# 指定目标 SQL 方言
schemapilot generate --dialect mysql

# 保存到指定文件
schemapilot generate --output migration.sql
```

#### 迁移执行

```bash
# 预览模式（不实际执行）
schemapilot migrate --sql-file migration.sql --dry-run

# 执行迁移（需确认）
schemapilot migrate --sql-file migration.sql

# 跳过确认直接执行
schemapilot migrate --sql-file migration.sql -y
```

#### 健康检查

```bash
# 查看健康评分
schemapilot health

# 详细报告
schemapilot health --detailed
```

#### TUI 仪表盘

```bash
# 启动交互式仪表盘
schemapilot dashboard
```

#### 迁移历史

```bash
# 查看最近 20 条历史
schemapilot history

# 查看最近 50 条
schemapilot history --limit 50
```

---

### 💡 设计思路与迭代规划

#### 设计理念

SchemaPilot 的核心设计理念是 **"部署前发现，而非部署后修复"**。通过将 Schema 变更纳入版本控制流程，让数据库结构变更像代码变更一样可追踪、可审查、可回滚。

#### 技术选型原因

- **Python 标准库** — 零依赖确保最大兼容性，用户无需解决依赖冲突
- **DAG 迁移图** — 线性迁移列表无法表达复杂的依赖关系，DAG 是更自然的模型
- **指纹校验** — 使用 SHA-256 生成 Schema 指纹，确保变更检测的准确性

#### 后续迭代计划

- [ ] 🔄 支持 Schema 版本回滚
- [ ] 📊 Web UI 仪表盘（基于 Flask/FastAPI）
- [ ] 🔗 CI/CD 集成（GitHub Actions、GitLab CI）
- [ ] 📧 漂移告警通知（邮件、Slack、钉钉）
- [ ] 🧪 Schema 变更的自动测试生成
- [ ] 📦 Docker 镜像发布
- [ ] 🌐 多语言国际化支持

---

### 📦 打包与部署指南

#### 作为工具库集成

```bash
# 安装
pip install schemapilot

# 在 CI/CD 中使用
schemapilot snapshot --label "pre-deploy"
schemapilot health --detailed
schemapilot diff --format json --output drift_report.json
```

#### MySQL/PostgreSQL 支持

```bash
# MySQL 支持
pip install schemapilot[mysql]

# PostgreSQL 支持
pip install schemapilot[postgresql]

# 全部可选依赖
pip install schemapilot[all]
```

---

### 🤝 贡献指南

欢迎社区贡献！请遵循以下规范：

1. 🍴 Fork 本仓库
2. 🌿 创建特性分支：`git checkout -b feat/amazing-feature`
3. ✅ 确保所有测试通过：`python -m pytest tests/`
4. 📝 使用 Angular 提交规范：`feat:` / `fix:` / `docs:` / `refactor:`
5. 🔀 提交 Pull Request

**Issue 反馈：** 请在 [Issues](https://github.com/gitstq/SchemaPilot/issues) 页面提交，包含：
- 复现步骤
- 预期行为 vs 实际行为
- Python 版本、操作系统、数据库类型

---

### 📄 开源协议

本项目基于 [MIT 协议](LICENSE) 开源，可自由使用、修改和分发。

---

<a id="-繁體中文"></a>

## 🔍 SchemaPilot - 輕量級資料庫 Schema 漂移偵測與智慧遷移引擎

> 🛡️ **零依賴** | 🗄️ **多資料庫** | 📊 **DAG 遷移圖** | 🖥️ **TUI 儀表板** | 💯 **健康評分**

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.8+-blue.svg" alt="Python 3.8+">
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="MIT License">
  <img src="https://img.shields.io/badge/Zero_Dependencies-✓-brightgreen.svg" alt="Zero Dependencies">
</p>

---

### 🎉 專案介紹

**SchemaPilot** 是一款輕量級的資料庫 Schema 漂移偵測與智慧遷移引擎，幫助開發者在部署前發現 ORM 模型定義與實際資料庫之間的結構差異。

**💡 解決的痛點：**
- 🤯 資料庫 Schema 與程式碼模型不一致，部署後才發現問題？
- 😱 手動對比 Schema 變更費時費力，容易遺漏？
- 📉 缺乏對 Schema 健康狀況的量化評估？
- 🔄 遷移 SQL 的執行順序難以管理？

**✨ 自研差異化亮點：**
- 🗄️ **多資料庫支援** — 同時支援 SQLite、MySQL、PostgreSQL
- 📊 **DAG 遷移圖** — 將遷移視為有向無環圖，自動計算依賴順序
- 💯 **健康評分系統** — 量化 Schema 健康狀況（0-100分）
- 🖥️ **TUI 儀表板** — 終端內直觀展示 Schema 概覽與漂移詳情
- 📦 **零依賴** — 核心功能無需安裝任何第三方套件

---

### ✨ 核心特性

| 特性 | 描述 |
|------|------|
| 📸 **Schema 快照** | 一鍵捕獲資料庫完整 Schema，支援標籤標記 |
| 🔍 **漂移偵測** | 智慧對比兩個快照，發現表/列/索引/外鍵的增刪改 |
| 📊 **DAG 遷移圖** | 自動生成依賴有序的遷移 SQL，支援拓撲排序 |
| 💯 **健康評分** | 基於漂移嚴重程度計算 Schema 健康分數（A-F 等級） |
| 🖥️ **TUI 儀表板** | 終端內視覺化展示 Schema 概覽與漂移狀態 |
| 📋 **遷移歷史** | 完整記錄所有快照、偵測、遷移操作歷史 |
| 📄 **多格式輸出** | 支援表格、JSON、YAML、SQL 四種輸出格式 |
| 🗄️ **多資料庫** | SQLite（內建）、MySQL、PostgreSQL 全覆蓋 |
| 🔧 **零依賴** | 核心功能僅需 Python 標準庫 |

---

### 🚀 快速開始

#### 環境需求

- 🐍 Python 3.8+
- 📦 pip（Python 套件管理器）

#### 安裝

```bash
# 從 PyPI 安裝（推薦）
pip install schemapilot

# 或從原始碼安裝
git clone https://github.com/gitstq/SchemaPilot.git
cd SchemaPilot
pip install -e .
```

#### 一鍵執行

```bash
# 1️⃣ 初始化設定
schemapilot init --db sqlite:///your_database.db

# 2️⃣ 捕獲 Schema 快照
schemapilot snapshot --label "v1.0-baseline"

# 3️⃣ 偵測 Schema 漂移
schemapilot diff

# 4️⃣ 檢視健康評分
schemapilot health

# 5️⃣ 產生遷移 SQL
schemapilot generate

# 6️⃣ 啟動 TUI 儀表板
schemapilot dashboard
```

---

### 📖 詳細使用指南

#### 初始化設定

```bash
# SQLite 資料庫
schemapilot init --db sqlite:///myapp.db

# MySQL 資料庫（需安裝 pymysql）
schemapilot init --db "mysql://user:pass@localhost:3306/mydb"

# PostgreSQL 資料庫（需安裝 psycopg2）
schemapilot init --db "postgresql://user:pass@localhost:5432/mydb"
```

#### 漂移偵測

```bash
# 對比最新快照與當前資料庫
schemapilot diff

# 對比兩個指定快照
schemapilot diff --baseline snapshot1.json --target snapshot2.json

# JSON 格式輸出
schemapilot diff --format json
```

#### 遷移 SQL 產生

```bash
# 自動產生遷移 SQL
schemapilot generate

# 指定目標 SQL 方言
schemapilot generate --dialect mysql
```

#### 健康檢查

```bash
# 檢視健康評分
schemapilot health

# 詳細報告
schemapilot health --detailed
```

---

### 💡 設計思路與迭代規劃

#### 設計理念

SchemaPilot 的核心設計理念是 **「部署前發現，而非部署後修復」**。透過將 Schema 變更納入版本控制流程，讓資料庫結構變更像程式碼變更一樣可追蹤、可審查、可回滾。

#### 後續迭代計畫

- [ ] 🔄 支援 Schema 版本回滾
- [ ] 📊 Web UI 儀表板
- [ ] 🔗 CI/CD 整合（GitHub Actions、GitLab CI）
- [ ] 📧 漂移警報通知
- [ ] 🧪 Schema 變更的自動測試產生
- [ ] 📦 Docker 映像檔發佈

---

### 📦 打包與部署指南

```bash
# 作為工具安裝
pip install schemapilot

# MySQL 支援
pip install schemapilot[mysql]

# PostgreSQL 支援
pip install schemapilot[postgresql]

# 全部可選依賴
pip install schemapilot[all]
```

---

### 🤝 貢獻指南

歡迎社群貢獻！請遵循以下規範：

1. 🍴 Fork 本倉庫
2. 🌿 建立特性分支：`git checkout -b feat/amazing-feature`
3. ✅ 確保所有測試通過：`python -m pytest tests/`
4. 📝 使用 Angular 提交規範
5. 🔀 提交 Pull Request

---

### 📄 開源協議

本專案基於 [MIT 協議](LICENSE) 開源，可自由使用、修改和分發。

---

<a id="english"></a>

## 🔍 SchemaPilot - Lightweight Database Schema Drift Detection & Intelligent Migration Engine

> 🛡️ **Zero Dependencies** | 🗄️ **Multi-Database** | 📊 **DAG Migration** | 🖥️ **TUI Dashboard** | 💯 **Health Scoring**

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.8+-blue.svg" alt="Python 3.8+">
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="MIT License">
  <img src="https://img.shields.io/badge/Zero_Dependencies-✓-brightgreen.svg" alt="Zero Dependencies">
  <img src="https://img.shields.io/badge/SQLite-✓-blue.svg" alt="SQLite">
  <img src="https://img.shields.io/badge/MySQL-✓-orange.svg" alt="MySQL">
  <img src="https://img.shields.io/badge/PostgreSQL-✓-purple.svg" alt="PostgreSQL">
</p>

---

### 🎉 Introduction

**SchemaPilot** is a lightweight database schema drift detection and intelligent migration engine that helps developers discover structural differences between ORM model definitions and actual databases **before deployment**.

**💡 Problems We Solve:**
- 🤯 Database schema out of sync with code models — only discovered after deployment?
- 😱 Manual schema comparison is tedious and error-prone?
- 📉 No quantitative assessment of schema health?
- 🔄 Migration SQL execution order is hard to manage?

**✨ What Makes Us Different:**
- 🗄️ **Multi-Database Support** — SQLite, MySQL, and PostgreSQL in one tool (unlike Stripe's pg-schema-diff which only supports PostgreSQL)
- 📊 **DAG Migration Graph** — Models migrations as a Directed Acyclic Graph with automatic dependency ordering
- 💯 **Health Scoring System** — Quantifies schema health on a 0-100 scale with A-F grading
- 🖥️ **TUI Dashboard** — Beautiful terminal UI for schema overview, drift details, and health visualization
- 🔍 **6 Drift Types** — Comprehensive detection of table/column/index/foreign key additions, removals, and modifications
- 📦 **Zero Dependencies** — Core functionality requires only Python standard library

---

### ✨ Core Features

| Feature | Description |
|---------|-------------|
| 📸 **Schema Snapshots** | One-click capture of complete database schema with label support |
| 🔍 **Drift Detection** | Intelligent comparison of snapshots to find table/column/index/FK changes |
| 📊 **DAG Migration** | Auto-generates dependency-ordered migration SQL with topological sort |
| 💯 **Health Scoring** | Calculates schema health score (A-F grade) based on drift severity |
| 🖥️ **TUI Dashboard** | Terminal UI for visualizing schema overview and drift status |
| 📋 **Migration History** | Complete audit trail of all snapshots, detections, and migrations |
| 📄 **Multi-Format Output** | Table, JSON, YAML, and SQL output formats |
| 🗄️ **Multi-Database** | SQLite (built-in), MySQL, and PostgreSQL support |
| 🔧 **Zero Dependencies** | Core features require only Python standard library |

---

### 🚀 Quick Start

#### Requirements

- 🐍 Python 3.8+
- 📦 pip (Python package manager)

#### Installation

```bash
# Install from PyPI (recommended)
pip install schemapilot

# Or install from source
git clone https://github.com/gitstq/SchemaPilot.git
cd SchemaPilot
pip install -e .
```

#### One-Minute Setup

```bash
# 1️⃣ Initialize configuration
schemapilot init --db sqlite:///your_database.db

# 2️⃣ Capture schema snapshot
schemapilot snapshot --label "v1.0-baseline"

# 3️⃣ Detect schema drift
schemapilot diff

# 4️⃣ Check health score
schemapilot health

# 5️⃣ Generate migration SQL
schemapilot generate

# 6️⃣ Launch TUI dashboard
schemapilot dashboard
```

---

### 📖 Detailed Usage

#### Initialize Configuration

```bash
# SQLite database
schemapilot init --db sqlite:///myapp.db

# MySQL database (requires pymysql)
schemapilot init --db "mysql://user:pass@localhost:3306/mydb"

# PostgreSQL database (requires psycopg2)
schemapilot init --db "postgresql://user:pass@localhost:5432/mydb"
```

#### Schema Snapshot Management

```bash
# Capture current schema snapshot
schemapilot snapshot

# Snapshot with label
schemapilot snapshot --label "before-migration"

# Custom output file
schemapilot snapshot --output custom_snapshot.json
```

#### Drift Detection

```bash
# Compare latest snapshot with current database
schemapilot diff

# Compare two specific snapshots
schemapilot diff --baseline snapshot1.json --target snapshot2.json

# JSON output format
schemapilot diff --format json

# Save report to file
schemapilot diff --output drift_report.json
```

#### Migration SQL Generation

```bash
# Auto-generate migration SQL
schemapilot generate

# Specify target SQL dialect
schemapilot generate --dialect mysql

# Save to specific file
schemapilot generate --output migration.sql
```

#### Migration Execution

```bash
# Dry run (preview without executing)
schemapilot migrate --sql-file migration.sql --dry-run

# Execute migration (requires confirmation)
schemapilot migrate --sql-file migration.sql

# Skip confirmation
schemapilot migrate --sql-file migration.sql -y
```

#### Health Check

```bash
# View health score
schemapilot health

# Detailed report
schemapilot health --detailed
```

#### TUI Dashboard

```bash
# Launch interactive dashboard
schemapilot dashboard
```

#### Migration History

```bash
# View recent 20 records
schemapilot history

# View recent 50 records
schemapilot history --limit 50
```

---

### 💡 Design Philosophy & Roadmap

#### Design Philosophy

SchemaPilot's core philosophy is **"detect before deploy, not fix after deploy."** By bringing schema changes into the version control workflow, database structural changes become as trackable, reviewable, and rollbackable as code changes.

#### Why These Tech Choices

- **Python Standard Library** — Zero dependencies ensure maximum compatibility
- **DAG Migration Graph** — Linear migration lists can't express complex dependencies; DAG is the natural model
- **SHA-256 Fingerprinting** — Ensures accurate change detection

#### Roadmap

- [ ] 🔄 Schema version rollback support
- [ ] 📊 Web UI dashboard (Flask/FastAPI)
- [ ] 🔗 CI/CD integration (GitHub Actions, GitLab CI)
- [ ] 📧 Drift alert notifications (Email, Slack, DingTalk)
- [ ] 🧪 Auto-test generation for schema changes
- [ ] 📦 Docker image release
- [ ] 🌐 i18n support

---

### 📦 Packaging & Deployment

```bash
# Install as a tool
pip install schemapilot

# MySQL support
pip install schemapilot[mysql]

# PostgreSQL support
pip install schemapilot[postgresql]

# All optional dependencies
pip install schemapilot[all]
```

#### CI/CD Integration Example

```yaml
# GitHub Actions example
- name: Check Schema Health
  run: |
    pip install schemapilot
    schemapilot init --db sqlite:///app.db
    schemapilot snapshot --label "ci-check"
    schemapilot health --detailed
```

---

### 🤝 Contributing

Contributions are welcome! Please follow these guidelines:

1. 🍴 Fork this repository
2. 🌿 Create a feature branch: `git checkout -b feat/amazing-feature`
3. ✅ Ensure all tests pass: `python -m pytest tests/`
4. 📝 Use Angular commit convention: `feat:` / `fix:` / `docs:` / `refactor:`
5. 🔀 Submit a Pull Request

**Bug Reports:** Please file at [Issues](https://github.com/gitstq/SchemaPilot/issues) with:
- Steps to reproduce
- Expected vs actual behavior
- Python version, OS, database type

---

### 📄 License

This project is licensed under the [MIT License](LICENSE) — free to use, modify, and distribute.
