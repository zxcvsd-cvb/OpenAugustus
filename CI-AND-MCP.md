# 自动化与集成说明（CI / MCP）

本文档说明本仓库支持的自动化构建方式，以及如何通过 MCP（Model Context Protocol）
把本仓库接入 AI 助手工作流。

---

## 1. GitHub Actions 自动构建（已启用）

### 工作流文件
```
.github/workflows/build.yml
```

### 触发条件

| 事件 | 说明 |
|---|---|
| `push` 到 `main` | 每次提交自动编译 |
| `pull_request` 到 `main` | PR 提交时编译验证 |
| `workflow_dispatch` | 手动触发（Actions 页面按钮） |

### 执行内容

1. `actions/checkout@v4` 拉取代码
2. `actions/setup-java@v4` 安装 **Temurin JDK 8**（含 Maven 缓存）
3. 校验 `libs/augustus-runtime-deps.jar` 存在（缺失直接 fail）
4. `mvn -B -DskipTests clean package`
5. 上传 `target/*.jar` 为 artifact（保留 30 天）

### 查看结果

```
https://github.com/zxcvsd-cvb/OpenAugustus/actions
```

### 为什么必须 JDK 8

`pom.xml` 中 `maven.compiler.source/target = 1.8`，且源码大量使用
Java 8 语法与 Minecraft 1.8.9 的混淆映射。**JDK 11+ 会因模块系统限制失败**
（如 `-Xbootclasspath` 不可用）。

---

## 2. 分支保护（已启用）

`main` 分支已配置：

| 规则 | 值 |
|---|---|
| 必需状态检查 | `Compile (JDK 8)` |
| 管理员强制 | 否 |
| 强制推送 | 允许（便于个人维护） |
| 禁止删除 | 是 |

**效果：** PR 必须通过 CI 编译才能合并。

---

## 3. MCP 集成

### 3.1 什么是 MCP

> Model Context Protocol 是一套开放协议，让 AI 助手以标准化方式访问外部工具与数据。

本项目仓库本身是**普通 Git 仓库**，不内置 MCP Server。要接入 MCP，需使用
**GitHub MCP Server**，它把 GitHub API 暴露为 MCP 工具集。

### 3.2 官方 GitHub MCP Server

| 项目 | 地址 |
|---|---|
| 仓库 | https://github.com/github/github-mcp-server |
| 传输方式 | `stdio`（本地进程）/ HTTP |
| 认证 | Personal Access Token（PAT） |

### 3.3 配置示例（Claude Desktop / 兼容客户端）

```json
{
  "mcpServers": {
    "github": {
      "command": "docker",
      "args": [
        "run", "-i", "--rm",
        "-e", "GITHUB_PERSONAL_ACCESS_TOKEN",
        "ghcr.io/github/github-mcp-server"
      ],
      "env": {
        "GITHUB_PERSONAL_ACCESS_TOKEN": "<你的 PAT>"
      }
    }
  }
}
```

**不用 Docker 的替代方案（Go 二进制）：**

```bash
# 1. 下载并编译
 git clone https://github.com/github/github-mcp-server
 cd github-mcp-server && go build -o github-mcp-server ./cmd/github-mcp-server

# 2. 配置
{
  "mcpServers": {
    "github": {
      "command": "/绝对路径/github-mcp-server",
      "args": ["stdio"],
      "env": { "GITHUB_PERSONAL_ACCESS_TOKEN": "<你的 PAT>" }
    }
  }
}
```

### 3.4 PAT 权限（最小可用）

| 权限 | 级别 | 用途 |
|---|---|---|
| `Contents` | Read & Write | 读写代码 |
| `Issues` | Read & Write | 管理 Issue |
| `Pull requests` | Read & Write | 管理 PR |
| `Actions` | Read | 查看 CI 状态 |
| `Metadata` | Read | 必需（自动包含） |

> ❌ **不要**授予 `admin` 全权限。
> ⚠️ **PAT 泄露后立即吊销**：`Settings → Developer settings → Personal access tokens`

### 3.5 可用 MCP 工具（与本仓库相关的）

| 工具 | 用途 |
|---|---|
| `search_repositories` | 搜索仓库 |
| `get_file_contents` | 读取源码 |
| `create_or_update_file` | 提交单文件 |
| `push_files` | 批量提交 |
| `create_pull_request` | 创建 PR |
| `list_issues` / `create_issue` | Issue 管理 |
| `list_workflow_runs` | 查看 CI 运行 |
| `get_job_logs` | 读取编译日志（排查构建失败） |

### 3.6 典型用法

```
「读取 CHANGELOG-CUSTOM.md 并总结本次定制的修复项」
→ get_file_contents(owner=zxcvsd-cvb, repo=OpenAugustus, path=CHANGELOG-CUSTOM.md)

「最近一次 CI 为什么失败」
→ list_workflow_runs → get_job_logs

「给 NameProtectHook 加一行注释并提 PR」
→ get_file_contents → create_or_update_file → create_pull_request
```

---

## 4. 本地自动构建

### 4.1 一键脚本

```bash
#!/usr/bin/env bash
set -euo pipefail

# 必须 JDK 8
export JAVA_HOME=${JAVA_HOME:-/usr/lib/jvm/java-8-zulu}
export PATH="$JAVA_HOME/bin:$PATH"

echo "[1/3] 检查运行时依赖"
test -f libs/augustus-runtime-deps.jar || { echo "缺少 libs/augustus-runtime-deps.jar"; exit 1; }

echo "[2/3] 编译"
mvn -B -DskipTests clean package

echo "[3/3] 产物"
ls -lh target/*.jar
```

### 4.2 离线构建

```bash
# 依赖已缓存时可离线
mvn -o -DskipTests compile

# 如需 jar（跳过 surefire，避免其插件缺失）
cd target/classes
jar cfm ../openaugustus-1.0.0.jar /tmp/MANIFEST.MF .
```

> **注意：** `mvn package` 会触发 surefire 插件。若离线环境缺该插件，
> 使用上述 `jar` 命令直接从 `target/classes` 打包。

---

## 5. 发布流程

### 手动发布

```bash
# 1. 打标签
git tag -a v1.0.0-custom -m "OpenAugustus b4.23.3 定制版"
git push origin v1.0.0-custom

# 2. 打包
mvn -B -DskipTests clean package

# 3. 在 GitHub Releases 页面手动上传 target/openaugustus-1.0.0.jar
```

### 当前发布

| 项目 | 值 |
|---|---|
| Release | [v1.0.0-custom](https://github.com/zxcvsd-cvb/OpenAugustus/releases/tag/v1.0.0-custom) |
| 附件 | `openaugustus-1.0.0.jar`（86.3 MB） |
| SHA256 | `5c8a31c93c4d6235f2e7785eabb61c0f7d70b3e1e1944e16feb1e8b73bcfe6c4` |

---

## 6. 常见问题

### CI 编译超时

4,581 个源文件，GitHub 免费 runner（2 核）约 **8–15 分钟**。工作流已设 `timeout-minutes: 60`。

### CI 报 `libs/augustus-runtime-deps.jar 缺失`

该文件 54.4 MB，已提交到仓库。若被 `.gitignore` 排除或 LFS 未拉取：

```bash
git lfs pull        # 若日后改用 LFS
# 或从 Release 附件下载
```

### MCP 连不上

| 症状 | 检查 |
|---|---|
| `401 Unauthorized` | PAT 是否过期 / 是否传对 env 变量名 |
| `404` | PAT 是否缺少 `repo` 或 `Contents` 权限 |
| `403` 限流 | 未认证请求每小时 60 次，认证后 5000 次 |
| 容器启动失败 | 确认 Docker 可用，或改用 Go 二进制 |

### 为什么 jar 只有 86 MB 而运行时需要更多

本 jar 含**编译产物 + 资源**（1,922 个资源文件）。
运行还需要 Minecraft 1.8.9 本体、OptiFine、LWJGL 等外部依赖，
由启动器（FCL）通过 `classpath` 提供。

---

*最后更新：随仓库 CI 配置一同维护。*
