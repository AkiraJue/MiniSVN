# MiniSVN

> 中文 &nbsp;|&nbsp; [English](#english)

MiniSVN 是一个轻量级的 SVN 图形化客户端。它底层调用系统已安装的 `svn` 命令行工具，之上提供一个小型桌面界面，用于日常 SVN 操作。

---

## 前置条件

| 依赖 | 最低版本 | 安装方式 |
|------|----------|----------|
| **Python** | 3.9+ | [python.org](https://www.python.org/downloads/) 或 `brew install python3` |
| **Subversion (SVN)** | 任意 | `brew install subversion` |

验证安装：

```sh
python3 --version    # 应显示 Python 3.9 或更高
svn --version --quiet
```

> 如果没有 `svn` 命令，MiniSVN 启动后会提示友好错误信息。

---

## 快速开始

### 安装

在项目根目录（包含 `pyproject.toml` 的目录）下运行：

```sh
# 1. 先升级 pip（旧版 pip 可能无法正确安装）
python3 -m pip install --upgrade pip

# 2. 安装 MiniSVN
python3 -m pip install .
```

安装完成后，将 Python 用户 bin 目录加入 PATH（安装输出中会提示具体路径）：

```sh
# macOS 通常是：
echo 'export PATH="$HOME/Library/Python/3.9/bin:$PATH"' >> ~/.zshrc
source ~/.zshrc

# 验证：
minisvn --help
```

> **提示**：如果不想安装，可以直接用下面的"开发模式"运行，无需任何安装步骤。

安装后可通过命令行直接启动：

```sh
minisvn
```

### 开发模式运行（无需安装）

在项目根目录下：

```sh
PYTHONPATH=src python3 -m minisvn
```

或者直接运行脚本：

```sh
PYTHONPATH=src python3 -m minisvn.gui
```

启动后浏览器会自动打开 `http://127.0.0.1:8765/`。

### 自定义端口 / 禁用自动打开浏览器

```sh
minisvn --port 9999 --no-open
```

---

## 界面功能

### Header 工具栏
- **项目路径选择器** — 下拉快速切换已配置的 SVN 工作副本
- **路径配置（⚙）** — 管理项目路径列表，多个以 `;` 分隔
- **Status** — 刷新文件状态
- **Update** — 从仓库更新
- **Cleanup** — 清理中断的操作

### 左侧面板 — 文件列表
- 按状态/路径排序，颜色区分文件状态：
  - 🔴 冲突 / 🟣 未版本控制 / 🔵 已修改 / 🟢 已添加 / 🔴 已删除
- 多选（Cmd/Shift/Ctrl + 点击）
- 右键菜单
- 双击查看 Diff

### 工具栏操作
- **Diff** — 查看选中文件的差异
- **Log** — 查看提交日志，支持选择 **最近 50 条 / 100 条 / 全部日志**
- **Revert** — 还原选中文件
- **Add** — 添加文件到版本控制
- **Delete** — 删除文件
- **Ignore** — 添加到 svn:ignore

### 右侧面板
- 命令输出区域
- 提交消息输入框
- Commit 按钮

### 冲突处理
- Update 后自动检测冲突文件
- 支持批量解决：使用本地 / 使用远程 / 标记已解决

---

## 命令行接口（CLI）

除图形界面外，MiniSVN 也提供命令行接口，便于调试和脚本集成：

```sh
minisvn-cli -C /path/to/working-copy status
```

支持的子命令：

| 命令 | 说明 |
|------|------|
| `status [paths]` | 查看文件状态 |
| `update [paths] [-r REV]` | 更新到指定版本 |
| `commit -m MSG [paths]` | 提交更改 |
| `revert paths [-R]` | 还原文件 |
| `log [paths] [-l N]` | 查看提交日志 |
| `diff [paths]` | 查看差异 |
| `add paths [--parents]` | 添加文件 |
| `remove paths [--force]` | 删除文件 |
| `resolve paths [--accept TYPE]` | 解决冲突 |
| `ignore paths` | 设置忽略规则 |
| `cleanup` | 清理工作副本 |

---

## 项目结构

```
MiniSVN/
├── pyproject.toml
├── README.md
├── src/
│   └── minisvn/
│       ├── __init__.py
│       ├── __main__.py       # 入口：python -m minisvn
│       ├── cli.py            # 命令行接口
│       ├── errors.py         # 异常定义
│       ├── gui.py            # GUI 入口
│       ├── svn_client.py     # SVN 操作封装
│       └── web_gui.py        # Web 服务器 + HTML/CSS/JS 前端
└── tests/
    └── test_svn_client.py
```

---

## 技术说明

MiniSVN **不**重新实现 SVN 的存储或协议层。所有 SVN 操作通过子进程调用系统 `svn` 二进制完成，专注于提供便捷的图形化交互体验。

- **后端**：Python 标准库（`http.server`、`subprocess`），零外部依赖
- **前端**：原生 HTML/CSS/JavaScript，无需 Node.js 或打包工具
- **数据持久化**：浏览器 `localStorage`（工作副本路径、项目路径列表）

---

## 许可证

MIT

---

<h2 id="english">MiniSVN</h2>

> [中文](#minisvn) &nbsp;|&nbsp; English

MiniSVN is a lightweight graphical SVN client. It uses the system `svn` command-line tool underneath and provides a small desktop UI for everyday SVN operations.

---

## Prerequisites

| Dependency | Minimum Version | Installation |
|------------|-----------------|--------------|
| **Python** | 3.9+ | [python.org](https://www.python.org/downloads/) or `brew install python3` |
| **Subversion (SVN)** | Any | `brew install subversion` |

Verify installation:

```sh
python3 --version    # Should show Python 3.9 or higher
svn --version --quiet
```

> If the `svn` command is missing, MiniSVN will show a friendly error message on launch.

---

## Quick Start

### Installation

Run from the project root directory (where `pyproject.toml` is located):

```sh
# 1. Upgrade pip first (older pip may fail to install correctly)
python3 -m pip install --upgrade pip

# 2. Install MiniSVN
python3 -m pip install .
```

After installation, add the Python user bin directory to your PATH (the install output will show the exact path):

```sh
# On macOS, typically:
echo 'export PATH="$HOME/Library/Python/3.9/bin:$PATH"' >> ~/.zshrc
source ~/.zshrc

# Verify:
minisvn --help
```

> **Tip**: If you prefer not to install, use the "Development Mode" below — no installation required.

Then launch from the command line:

```sh
minisvn
```

### Development Mode (without installing)

From the project root directory:

```sh
PYTHONPATH=src python3 -m minisvn
```

Or run the script directly:

```sh
PYTHONPATH=src python3 -m minisvn.gui
```

A browser tab will open automatically at `http://127.0.0.1:8765/`.

### Custom Port / Disable Auto-Open

```sh
minisvn --port 9999 --no-open
```

---

## UI Features

### Header Toolbar
- **Project Path Selector** — dropdown to quickly switch between configured SVN working copies
- **Path Settings (⚙)** — manage project path list (multiple paths separated by `;`)
- **Status** — refresh file status
- **Update** — update from repository
- **Cleanup** — clean up interrupted operations

### Left Panel — File List
- Sort by status or path, color-coded file statuses:
  - 🔴 Conflicted / 🟣 Unversioned / 🔵 Modified / 🟢 Added / 🔴 Deleted
- Multi-select (Cmd/Shift/Ctrl + click)
- Right-click context menu
- Double-click to view Diff

### Toolbar Actions
- **Diff** — view changes for selected files
- **Log** — view commit history, with options for **last 50 / 100 / all entries**
- **Revert** — revert selected files
- **Add** — add files to version control
- **Delete** — remove files
- **Ignore** — add to svn:ignore

### Right Panel
- Command output area
- Commit message input
- Commit button

### Conflict Resolution
- Auto-detects conflicted files after Update
- Batch resolution: Use Local / Use Remote / Mark Resolved

---

## Command-Line Interface (CLI)

In addition to the GUI, MiniSVN provides a CLI for debugging and scripting:

```sh
minisvn-cli -C /path/to/working-copy status
```

Supported subcommands:

| Command | Description |
|---------|-------------|
| `status [paths]` | Show file status |
| `update [paths] [-r REV]` | Update to a revision |
| `commit -m MSG [paths]` | Commit changes |
| `revert paths [-R]` | Revert files |
| `log [paths] [-l N]` | Show commit log |
| `diff [paths]` | Show diff |
| `add paths [--parents]` | Add files |
| `remove paths [--force]` | Remove files |
| `resolve paths [--accept TYPE]` | Resolve conflicts |
| `ignore paths` | Set ignore patterns |
| `cleanup` | Clean up working copy |

---

## Project Structure

```
MiniSVN/
├── pyproject.toml
├── README.md
├── src/
│   └── minisvn/
│       ├── __init__.py
│       ├── __main__.py       # Entry: python -m minisvn
│       ├── cli.py            # CLI interface
│       ├── errors.py         # Exception definitions
│       ├── gui.py            # GUI entry point
│       ├── svn_client.py     # SVN operation wrapper
│       └── web_gui.py        # Web server + HTML/CSS/JS frontend
└── tests/
    └── test_svn_client.py
```

---

## Technical Notes

MiniSVN does **not** reimplement SVN storage or protocols. All SVN operations are performed by calling the system `svn` binary via subprocess. The project focuses on providing a convenient graphical interface.

- **Backend**: Python standard library only (`http.server`, `subprocess`), zero external dependencies
- **Frontend**: Vanilla HTML/CSS/JavaScript, no Node.js or bundler required
- **Persistence**: Browser `localStorage` (working copy path, project path list)

---

## License

MIT
