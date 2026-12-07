# 贡献指南

感谢参与 OpenAugustus 定制版！提交前请先读以下约定。

---

## 1. 开发环境

```bash
git clone https://github.com/zxcvsd-cvb/OpenAugustus.git
cd OpenAugustus

export JAVA_HOME=/path/to/jdk8
export PATH="$JAVA_HOME/bin:$PATH"

mvn -B -DskipTests compile      # 首次约 5-10 分钟
```

**必须 JDK 8。** JDK 11+ 会因 `-Xbootclasspath` 移除而失败。

---

## 2. 硬性约定

### 2.1 不要破坏这些已验证的行为

| 行为 | 关键点 | 文件 |
|---|---|---|
| 背景图片渲染 | `render()` 无参，内部用 `ScaledResolution` | `CustomBackgroundManager` |
| 懒加载 | `hasTexture()` 必须“已选择即 true” | 同上 |
| 主菜单注入点 | 在 `drawContent` 内、`drawDefaultBackground` 之后 | 两个 `*MainMenuScreen` |
| NameProtect | 7 处注入点缺一不可 | `NameProtectHook` + 注入脚本 |
| 颜色值 | **必须钳制在 0-255** | 任何 `new Color(...)` |

### 2.2 颜色值的血泪教训

曾经因为给 `TabList` 传了超范围的颜色：
```java
// 崩渍写法（Blue > 255）
new Color(162, 250, 999)
```
导致：
```
IllegalArgumentException: Color parameter outside of expected range: Blue
  at net.augustus.modules.render.TabList.<init>(TabList.java:44)
  ↓
NullPointerException: Initializing game
  at GuiMainMenu.initGui(GuiMainMenu.java:236)
```

**写颜色时一律使用：**
```java
static int clamp(int v) { return v < 0 ? 0 : (v > 255 ? 255 : v); }
new Color(clamp(r), clamp(g), clamp(b))
```

---

## 3. 提交规范

### 提交信息格式

```
<type>: <简短描述>

<详细说明（可选）>

<影响范围 / 备注（可选）>
```

| type | 含义 |
|---|---|
| `feat` | 新功能 |
| `fix` | 修复 Bug |
| `remove` | 删除 / 回滚 |
| `refactor` | 重构（无行为变更） |
| `docs` | 文档 |
| `ci` | 构建 / 工作流 |
| `perf` | 性能 |

### 示例

```
fix: 修复背景重启后重置

根因: hasTexture() 在已选择但纹理未加载时返回 false，
导致 render() 里的懒加载永不触发（死锁）。

修复: hasTexture() 改为“已选择即 true”。
影响: CustomBackgroundManager
```

---

## 4. PR 要求

提交 PR 前请确认：

- [ ] `mvn -DskipTests clean package` 通过
- [ ] 已在真机（FCL / Android arm64）启动到主菜单
- [ ] 相关功能已手动测试
- [ ] 若为行为变更，已同步更新 `CHANGELOG-CUSTOM.md`
- [ ] 未引入超范围颜色值
- [ ] 未提交 `target/`、`.log`、`.iml` 等产物

---

## 5. 不需要的改动

以下内容**请勿提交**：

- `target/` 下任何文件
- IDE 配置（`.idea/`、`.vscode/`、`*.iml`）
- 日志文件（`*.log`）
- 个人背景图片 / 配置文件
- 反编译工具产物

---

## 6. 架构注意事项

### 6.1 源码 vs 字节码

本项目历史上有部分定制通过 **ASM 字节码注入** 完成。当前源码已**补齐**这些实现：

| 功能 | 源码状态 |
|---|---|
| `Augustus.customBackgroundManager` | 已入源码（字段+初始化+getter） |
| 主菜单背景渲染 | 已入源码（两个 `drawContent`） |
| 视频字段移除 | 源码本就没有，无需处理 |

**今后请直接改源码**，不要再依赖 ASM 脚本，以保证可复现构建。

### 6.2 注册模块

`Module` 构造时**自动调用** `registerInCategory()` 并向 `ModuleRegistry` 注册，
无需修改 `ModuleManager`。

### 6.3 背景目录

统一为 `<游戏目录>/Augustus/gui/background/`，
不要再使用 `nyxclient/`。

---

## 7. 参考文档

| 文档 | 内容 |
|---|---|
| [CHANGELOG-CUSTOM.md](CHANGELOG-CUSTOM.md) | 所有变更与根因分析 |
| [CI-AND-MCP.md](CI-AND-MCP.md) | 构建、CI、MCP |
| [version/README.md](version/README.md) | 版本清单与安装 |

---

*提交前最后检查：`git status` 里没有不该有的文件。*
