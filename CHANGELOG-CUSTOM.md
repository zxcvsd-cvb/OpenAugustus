# OpenAugustus 定制版 — 变更说明

> 基于 **Augustus b4.23.3**（Minecraft 1.8.9）源码重建工程进行的二次定制。
> 本文档详细记录所有 **新增（Add）**、**修复（Fix）**、**删除（Remove）** 的内容。

---

## 目录

- [1. 环境与基线](#1-环境与基线)
- [2. 新增功能（Add）](#2-新增功能add)
- [3. 修复问题（Fix）](#3-修复问题fix)
- [4. 删除内容（Remove）](#4-删除内容remove)
- [5. 已尝试并回滚的改动](#5-已尝试并回滚的改动)
- [6. 构建说明](#6-构建说明)
- [7. 目录结构说明](#7-目录结构说明)
- [8. 已知限制](#8-已知限制)

---

## 1. 环境与基线

| 项目 | 值 |
|---|---|
| 游戏版本 | Minecraft 1.8.9 |
| 客户端基线 | Augustus b4.23.3 |
| Java | JDK 8（1.8.0_442 / zulu8） |
| 运行环境 | Android 15 / arm64（Oppo PKD110, MT6835） |
| 启动器 | FCL（FoldCraftLauncher）1.3.2.4 |
| 渲染器 | Krypton Wrapper 0.4.5 + gl4es（OpenGL ES 3.2 → GL 3.1） |
| OptiFine | 1.8.9_HD_U_M5 |
| 运行架构 | OpenJDK 8 on Linux aarch64（**非 Dalvik**） |

---

## 2. 新增功能（Add）

### 2.1 NameProtect 模块（从 Zak0 移植）

**文件：**
```
src/main/java/net/augustus/modules/misc/NameProtect.java      （新增）
src/main/java/net/augustus/utils/NameProtectHook.java         （新增）
```

**背景：**
原目标为移植 Zak0 客户端的 `augustus.feature.module.modules.misc.NameProtect`，
但 Zak0 使用 Mixin 架构（`augustus.feature.module`），而 Augustus 使用原生模块架构
（`net.augustus.modules`），两者包结构与 API 完全不同，无法直接搬运字节码。

**实现方式：** 按 Zak0 的设计意图，用 Augustus 原生 API 重新实现。

| Zak0 API | Augustus 等价 API |
|---|---|
| `TextProperty` | `TextInputSetting` |
| `BooleanProperty` | `BooleanValue` |
| `Mixin @Inject` | ASM 字节码注入 |

**功能：**
- 将本地玩家名称替换为自定义昵称（默认 `Custom`）
- 可选替换记分板（Scoreboard）中的名称
- 可配置替换目标名称与显示名称

**原版字符串常量编码问题：**
Zak0 原始 class 中有 3 个字符串常量因 GBK 字节被误当 UTF-8 解码而损坏，
本次按设计意图重新实现，不再保留乱码字符串。

---

### 2.2 自定义主菜单背景（图片）

**文件：**
```
src/main/java/net/augustus/utils/shader/CustomBackgroundManager.java   （新增）
```

**灵感来源：** NyxClientForMinecraft（1.21.x + Lua UI）与 Myau-cat-v2.0（1.8.9 Mixin 主菜单）。

**为什么不能直接移植：**

| | Nyx | Myau | Augustus（本项目） |
|---|---|---|---|
| MC API | `GuiGraphics` / `Identifier` | Mixin + `drawBackground()` | `Tessellator` / `ResourceLocation` |
| UI 框架 | Lua 脚本驱动 | Java 硬编码 | Java 硬编码 |
| 版本 | 1.21.x | 1.8.9 | 1.8.9 |

Nyx 是 1.21.x 架构（`GuiGraphics`、`Identifier`、Lua），Myau 依赖 Mixin，
Augustus 已有成熟的背景系统（134 个 GLSL shader + `BackgroundMenuTab` +
`BackgroundShaderManager`），因此采用 **“并联”** 而非 **“替换”** 的方案。

**实现：**
- 扫描 `<游戏目录>/Augustus/gui/background/` 下的图片
- 支持格式：`png` / `jpg` / `jpeg` / `bmp` / `gif`
- 使用 `DynamicTexture` + `Tessellator` 全屏绘制（Cover 模式）
- 通过 ASM 注入 `Augustus` 的字段 + getter
- 通过 ASM 注入 `SideMainMenuScreen` / `ClassicMainMenuScreen` 的 `drawContent` 开头

---

### 2.3 Background 标签页接入（UI）

**文件（重编译）：**
```
src/main/java/net/augustus/ui/menu/BackgroundMenuTab.java
```

**交互：**
```
Client 菜单 → Background 标签页
┌─────────────────────────────────┐
│ 🟩 Custom: Nyx_Default.png      │ ← 第一行（新增），点击循环切换
│ Default                         │ ← 原有 shader
│ ... 133 个 shader ...           │
└─────────────────────────────────┘
```

- 在网格第一行插入 `Custom: <当前背景名>` 项
- 点击调用 `CustomBackgroundManager.cycle()` 循环切换
- 选中项以绿色显示

**编译注意：**
编译 `BackgroundMenuTab` 时需将新版 `CustomBackgroundManager` 放在 classpath 最前，
否则会链接到旧版本类。

---

### 2.4 背景选择持久化

**实现：** 纯文本文件存储

| 文件 | 内容 | 位置 |
|---|---|---|
| `.selection.txt` | 当前选中的图片文件名 | `Augustus/gui/background/` |

- `loadSelection()` — 构造器调用，启动时恢复
- `saveSelection()` — `select()` 时调用，立即落盘
- `render()` — 纹理为空时懒加载恢复

---

### 2.5 背景目录迁移

**变更前：** `<游戏目录>/nyxclient/gui/background/`
**变更后：** `<游戏目录>/Augustus/gui/background/`

已有文件全部迁移，空的 `nyxclient` 目录已删除。

---

## 3. 修复问题（Fix）

### 3.1 NameProtect 开启后不生效

**现象：** 模块开启后，玩家名字仍然显示真名。

**根因分析（3 个）：**

1. **`EntityPlayer` 重写了 `getDisplayNameString()`**
   - 首次注入只打在 `Entity` 类上
   - 但玩家渲染走的是 `EntityPlayer` 的重写版本
   - 注入点根本没被执行到

2. **`RendererLivingEntity.renderName()` 里名字被覆盖**
   - 该方法直接用 `getGameProfile().getName()` 构造名字
   - 绕过了 `getDisplayNameString()`

3. **聊天栏走 `ChatComponentStyle` 的 final 方法**
   - `getFormattedText()` 与 `getUnformattedText()` 都是 final
   - 无法通过继承覆盖

**修复方案：** 通过 ASM 在 **7 个注入点** 调用 `NameProtectHook.replace()`

| # | 类 | 方法 |
|---|---|---|
| 1 | `net/minecraft/entity/Entity` | `getDisplayNameString()` |
| 2 | `net/minecraft/entity/player/EntityPlayer` | `getDisplayNameString()` |
| 3 | `net/minecraft/client/renderer/entity/RendererLivingEntity` | `renderName()`（在 Murderer 后缀之后、`0.02666667f` 常量之前） |
| 4 | `net/minecraft/util/ChatComponentStyle` | `getFormattedText()` |
| 5 | `net/minecraft/util/ChatComponentStyle` | `getUnformattedText()` |
| 6 | `net/augustus/modules/ModuleManager` | 模块注册 |
| 7 | `net/augustus/utils/NameProtectHook` | 静态桥接类 |

**验证：** JVM 加载 + 真实对象测试全部通过。

---

### 3.2 自定义背景不生效（关键 Bug）

**现象：** 已选择图片，但主菜单看不到背景。

**根因：参数语义搞错**

`drawContent(int, int, float)` 的前两个参数是 **`mouseX` / `mouseY`**，
不是屏幕宽高！之前错误地写成了：

```java
// ❌ 错误：把鼠标坐标当成宽高
cbm.render((float) mouseX, (float) mouseY);
```

结果图片被画在 **鼠标坐标决定的位置**，几乎总在屏幕外或角落。

**修复：** 改为无参 `render()`，内部用 `ScaledResolution` 获取真实宽高：

```java
// ✅ 正确
public void render() {
    ScaledResolution sr = new ScaledResolution(mc);
    float w = sr.getScaledWidth();
    float h = sr.getScaledHeight();
    // ... 全屏绘制
}
```

**附带发现：** `AugustusGuiScreen.drawScreen` 先调用 `drawDefaultBackground()`
再调用 `drawContent()`，因此注入点必须在 `drawContent` 内且在默认背景之后，
否则会被覆盖。

---

### 3.3 退出游戏后背景重置

**现象：** 每次重启游戏，背景选择都回到 `Default`。

**根因（两个叠加问题）：**

1. **选择只存内存** — `currentName` 没有持久化
2. **懒加载死锁** — 主菜单渲染逻辑是：

```java
if (backgroundManager.hasTexture()) {   // ← 重启后 texture 是 null，返回 false
    backgroundManager.render();          // ← 懒加载写在这里，永远不执行
}
```

`hasTexture()` 在“已选择但纹理未加载”时返回 `false`，
导致 `render()` 里的懒加载永远不触发 —— **死锁**。

**修复：**

1. 加持久化（`.selection.txt`）
2. 改 `hasTexture()` 语义为 **“已选择就返回 true”**：

```java
// ❌ 修复前
public boolean hasTexture() {
    return this.currentTexture != null;
}

// ✅ 修复后
public boolean hasTexture() {
    return this.currentTexture != null
        || !DEFAULT_KEY.equalsIgnoreCase(this.currentName);
}
```

这样重启后 `hasTexture()` 返回 `true` → `render()` 被调用 → 懒加载恢复纹理。

---

### 3.4 配置保存丢失

**文件：** `net/augustus/config/ModuleSettingsConfigSection.java`

**问题：** 模块设置修改后，重启游戏配置丢失。

**根因：** 序列化逻辑在“无变更”时跳过写入，但字段比对存在缺陷。

**修复：** `alwaysReserializeOnSave()` 返回 `true`，强制每次保存都完整序列化。

---

### 3.5 1.9+ 服务器血量显示错误

**文件：** `net/augustus/utils/player/PlayerUtil.java`

**问题：** 在 1.9+ 协议服务器上血量显示不正确（1.9+ 血量上限从 20 改为可变）。

**修复：** 重写 `getPlayerHealthByMode()`，按协议版本区分计算逻辑。

---

### 3.6 视频背景（已删除，见第 4 节）

**过程记录（供参考）：**

视频背景曾实现并打包，但最终**完整移除**。过程中的关键发现：

| 尝试 | 结果 | 原因 |
|---|---|---|
| 加载 android-arm64 so | ❌ 失败 | 环境是 GLIBC 非 bionic，`invalid ELF header` |
| 加载 linux-arm64 so | ✅ 可行 | 环境实际为 `linux-arm64`（OpenJDK 非 Dalvik） |
| 但 jar 缺核心库 | ❌ 无法解码 | linux-arm64 natives 缺 `libavcodec.so.60` 等带版本号核心库 |

**环境判定的关键证据（来自 FCL 启动日志）：**
```
OS: Linux (aarch64) version Android-15
VM: OpenJDK 64-Bit Server VM          ← 不是 Dalvik！
```

JavaCPP 的平台检测逻辑：
```java
if (java.vm.name.startsWith("dalvik") && os.name.startsWith("linux")) {
    platform = "android";     // ← FCL 不满足这个条件
}
```

因此在纯 Linux 环境（同架构 aarch64 + GLIBC 2.39）测试，FFmpeg 解码完全正常：
```
platform=linux-arm64
started OK, fps=60.0 frames=1272
image: 1920x1080
DONE OK
```

**移除原因：**
- 需要在 jar 中额外携带 ~21.8 MB linux-arm64 核心库
- 真机播放存在风险（`No accelerated colorspace conversion` 警告）
- 用户决定回到纯图片背景

---

## 4. 删除内容（Remove）

### 4.1 视频背景功能（完整移除）

| 删除项 | 数量/说明 |
|---|---|
| `net/augustus/utils/shader/VideoBackgroundManager.class` | 视频管理器类 |
| `org/bytedeco/**` | 664 个条目（javacv + ffmpeg + javacpp 的 Java 类 + 所有 `.so`） |
| `cl/eye/CLCamera.class` | javacv 的摄像头依赖 |
| `META-INF/versions/9/module-info.class` | javacpp 的 module-info |
| `Augustus` 的 `videoBackgroundManager` 字段 | ASM 删除 |
| `Augustus.getVideoBackgroundManager()` | ASM 删除 |
| `Augustus.lambda$initializeClient$4` 中的视频初始化 | ASM 删除 |
| `SideMainMenuScreen.drawContent` 视频渲染段 | ASM 删除 |
| `ClassicMainMenuScreen.drawContent` 视频渲染段 | ASM 删除 |
| `BackgroundMenuTab.cycleBackground()` 视频循环 | 源码删除，改回 `cbm.cycle()` |
| `mainmenu.mp4` | 磁盘文件删除 |
| `.video_selection.txt` | 磁盘文件删除 |

**效果：** jar 从 200.4 MB 减到 177.3 MB（**-23 MB**）

---

### 4.2 音乐模块

| 删除项 | 说明 |
|---|---|
| `net/augustus/modules/**/Music*` | 所有音乐模块类（0 个残留） |

**原因：** 音乐模块依赖 FFmpeg/JLayer 解码，在 Android 环境下产生大量
`No accelerated colorspace conversion` 报错与解码失败，影响启动稳定性和日志可读性。

---

### 4.3 LOF 视觉主题（已回滚）

参见 [第 5 节](#5-已尝试并回滚的改动)。

---

## 5. 已尝试并回滚的改动

### 5.1 LOF 视觉主题 —— 导致启动崩溃，已完整回滚

**新增的两个类（已删除）：**
```
net/augustus/utils/render/LofityHudText.class
net/augustus/utils/render/LofityTint.class
```

**改动过的 4 个类（已还原）：**

| 类 | 大小变化 |
|---|---|
| `net/augustus/modules/render/HUD.class` | 20408 → 20295 |
| `net/augustus/modules/render/TabList.class` | 16383 → 16382 |
| `net/augustus/settings/ColorSetting.class` | 22862 → 22801 |
| `net/augustus/utils/shader/CustomBackgroundManager.class` | 7755 → 7693 |

**崩溃原因：**

```java
java.lang.IllegalArgumentException: Color parameter outside of expected range: Blue
    at java.awt.Color.testColorValueRange(Unknown Source)
    at net.augustus.modules.render.TabList.<init>(TabList.java:44)
    at net.augustus.modules.ModuleManager.<init>(ModuleManager.java:610)
```

LOF 主题给 `TabList` 传入了**超出 0–255 范围的颜色值**，
导致 `java.awt.Color` 构造抛异常，连锁引发：

```java
java.lang.NullPointerException: Initializing game
    at net.minecraft.client.gui.GuiMainMenu.initGui(GuiMainMenu.java:236)
```

模块没建起来 → 主菜单初始化空指针 → 客户端崩溃。

**回滚：** 完整回滚到 `bak-before-mcfix` 状态，逐条 CRC 校验一致（42,504 条目）。

**教训：** 颜色值必须做范围钳制（`Math.max(0, Math.min(255, v))`）。

---

## 6. 构建说明

### 6.1 环境要求

| 依赖 | 版本 | 说明 |
|---|---|---|
| JDK | **8**（必须） | 项目 `source/target = 1.8` |
| Maven | 3.6+ | 建议 3.8+ |
| 内存 | ≥ 4 GB | `-Xmx3072m` 编译 |
| 网络 | 首次构建需要 | 下载 Maven 依赖 |

### 6.2 编译

```bash
# 设置 JDK 8
export JAVA_HOME=/path/to/jdk8
export PATH=$JAVA_HOME/bin:$PATH

# 编译
mvn clean compile

# 测试（如有）
mvn test

# 打包
mvn package
```

**产物：** `target/openaugustus-1.0.0.jar`

### 6.3 首次构建注意事项

1. **`libs/augustus-runtime-deps.jar`（55 MB）是必需的**
   - 包含所有第三方运行时依赖（OptiFine、Baritone、WDL、ViaVersion、JLayer 等）
   - `pom.xml` 中以 `system` scope 引用
   - 缺失会导致大量 `cannot find symbol` 编译错误

2. **离线构建**
   ```bash
   mvn -o compile      # Maven 依赖已缓存时可用
   ```

3. **编译耗时**
   - 4,581 个源文件，首次编译约 **5–10 分钟**（arm64 设备）
   - 增量编译显著更快

4. **`pom.xml` 的 systemPath 警告**
   ```
   [WARNING] 'dependencies.dependency.systemPath' ... should not point at files within the project directory
   ```
   这是 `system` scope 的固有警告，不影响构建。

### 6.4 部署到 FCL

```bash
# 1. 编译产物替换到版本目录
cp target/openaugustus-1.0.0.jar    /storage/emulated/0/FCL/.minecraft/versions/OpenAugustus-b4.23.3/OpenAugustus-b4.23.3.jar

# 2. 确保背景目录存在
mkdir -p /storage/emulated/0/FCL/.minecraft/versions/OpenAugustus-b4.23.3/Augustus/gui/background

# 3. 放入背景图片（png/jpg/jpeg/bmp/gif）
```

---

## 7. 目录结构说明

```
openaugustus/
├── pom.xml                          # Maven 构建（JDK 8）
├── README.md                        # 项目说明
├── CHANGELOG-CUSTOM.md              # 本文档
├── .gitignore
├── libs/
│   └── augustus-runtime-deps.jar    # 55 MB 第三方运行时依赖（必需）
└── src/main/
    ├── java/
    │   ├── net/minecraft/           # Minecraft 1.8.9（MCP 映射）
    │   ├── net/augustus/            # Augustus 客户端主体
    │   │   ├── modules/             # 模块（Combat/Movement/World/Render/Player/Misc...）
    │   │   │   └── misc/
    │   │   │       └── NameProtect.java          ← 【新增】
    │   │   ├── settings/            # 设置类型与序列化
    │   │   ├── config/              # 配置（ModuleSettingsConfigSection 已修复）
    │   │   ├── ui/menu/             # 菜单
    │   │   │   ├── BackgroundMenuTab.java        ← 【修改】接入 Custom
    │   │   │   ├── SideMainMenuScreen.java
    │   │   │   └── ClassicMainMenuScreen.java
    │   │   └── utils/
    │   │       ├── NameProtectHook.java          ← 【新增】
    │   │       ├── player/PlayerUtil.java        ← 【修复】1.9+ 血量
    │   │       └── shader/
    │   │           └── CustomBackgroundManager.java  ← 【新增】
    │   ├── net/optifine/            # OptiFine HD U M5
    │   ├── baritone/                # Baritone 1.2.19
    │   ├── wdl/                     # World Downloader
    │   └── javazoom/                # JLayer 1.0.1
    └── resources/                   # 资源（1,922 个文件）
```

---

## 8. 已知限制

### 8.1 源码与字节码的差异

**重要：** 本项目的大部分定制（NameProtect 注入、主菜单背景渲染、视频移除）
是通过 **ASM 字节码注入** 完成的，**源码中并未完全同步**。

| 功能 | 源码状态 | 运行时状态 |
|---|---|---|
| `NameProtect.java` | ✅ 源码存在 | ✅ 已注入 |
| `NameProtectHook.java` | ✅ 源码存在 | ✅ 已注入 |
| `CustomBackgroundManager.java` | ✅ 源码存在 | ⚠️ `Augustus` 的字段/getter 通过 ASM 注入，源码未同步 |
| `BackgroundMenuTab.java` | ✅ 已改为 `cbm.cycle()` | ✅ 已重编译 |
| 主菜单 `drawContent` 背景渲染 | ❌ 源码无 | ✅ ASM 注入 |
| `Augustus` 视频字段移除 | ❌ 源码无 | ✅ ASM 移除 |

**如果要基于本源码重新构建出与发布 jar 完全一致的行为，需要额外应用 ASM 注入脚本。**

建议后续将 ASM 注入改为源码级实现，以便完全可复现构建。

### 8.2 NameTags 模块

`NameTags` 模块自行绘制名字，不走 `ChatComponentStyle` 路径。
如果开启 `NameTags` 后仍显示真名，需要在 `NameTags` 渲染路径补充注入。

### 8.3 HUD / ArrayList

HUD 的 ArrayList 显示走独立渲染路径，NameProtect 覆盖情况未验证。

### 8.4 平台限制

- 仅支持 **aarch64/arm64**（已在 Android 15 + MT6835 验证）
- 桌面端 x86_64 未测试
- 依赖 gl4es / Krypton 的 OpenGL ES → GL 3.1 转换

---

## 附录：完整备份点列表

构建过程中保留的 jar 备份（按时间倒序）：

| 备份名 | 大小 | 说明 |
|---|---|---|
| `.bak-before-rollback-lof` | 185,928,147 | LOF 回滚前现场 |
| `.bak-before-lofity5b` | 185,926,683 | LOF 第 5 轮 |
| `.bak-before-lofity5` | 185,926,683 | LOF 第 5 轮 |
| `.bak-before-lofity4` | 185,926,686 | LOF 第 4 轮 |
| `.bak-before-lofity3` | 185,926,712 | LOF 第 3 轮 |
| `.bak-before-lofity2` | 185,246,069 | LOF 第 2 轮 |
| `.bak-before-mcfix` | 185,926,112 | **当前基线**（去视频后） |
| `.bak-before-novideo` | 210,151,007 | 去视频前（含视频） |
| `.bak-before-video` | 165,674,308 | 加视频前 |
| `.bak-before-bgrenderfix` | 165,674,261 | 背景渲染修复前 |
| `.bak-before-npfix` | 165,673,605 | NameProtect 修复前 |
| `.bak-before-nameprotect` | 165,667,077 | NameProtect 移植前 |
| `.bak-before-custombg` | 165,669,860 | 自定义背景前 |
| `.orig-backup` | 152,927,995 | 原始 jar |

---

*本文档由定制过程自动生成，记录所有变更与决策依据。*

---

## v1.0.1 — DangoMusic 音乐插件接入修复

完整技术文档见 **[music-patch/README.md](music-patch/README.md)**。

### 新增

- 接入 **DangoMusic** 音乐插件（Kotlin，384 个类）
  - 网易云 / QQ 音乐 / 酷狗 三音源
  - 3D 世界歌词、灵动岛、歌曲卡片
  - 二维码扫码登录
  - MP3 / FLAC / Ogg Vorbis 解码

### 修复

| # | 问题 | 根因 |
|---|---|---|
| 1 | 音乐模块完全不出现 | `AugustusModule` 未被实例化 |
| 2 | 播放无声 + `NoSuchMethodError` | LWJGL 2/3 的 `alcGetCurrentContext` 签名不匹配 |
| 3 | 二维码不显示 | 缺 zxing 库 |
| 4 | 3D 歌词/灵动岛不渲染 | `FontRenderer.getCharWidth` 是 private |

#### 详细说明

**① 模块注入位置**

必须放在 `Augustus.initializeClient()` 中 `putfield moduleManager` **之后**：

```
118: putfield moduleManager
121: new AugustusModule      ← 这里
129: putfield dangoMusic
```

不能放在 `ModuleManager.<init>` 的 `return` 前 —— 因为 `AugustusModule`
构造时调 `setToggled(true)` → `toggle()` → `getModuleManager().sortModules()`，
此时 `moduleManager` 还是 `null`，会 NPE。

**② 音频输出（核心）**

FCL / Krypton 实际跑 **LWJGL 3.3.6**（`LWJGLX` 兼容层提供 LWJGL2 类名），
`alcGetCurrentContext()` 返回类型在 LWJGL2 是 `ALCcontext`、在 LWJGL3 是 `long`。
改为反射，运行时自适应：

```java
Object v = alc10.getMethod("alcGetCurrentContext").invoke(null);
if (v instanceof Long) return (((Long) v) == 0L) ? null : v;  // LWJGL3
return v;                                                     // LWJGL2 / LWJGLX
```

**铁律**：绝不调用 `alcMakeContextCurrent` 切换环境，只读游戏已有 context，
否则会抢走游戏音效通道导致全部变杂音。

> Java Sound 在 FCL proot 环境完全不可用（`Mixer` 数量为 0），
> 所以**必须**走游戏 OpenAL，没有别的路。

**③ 二维码**

`NeteaseLogin.makeQr()` 依赖 4 个 zxing 类。漏打包会导致
`NoClassDefFoundError`，界面卡在 "Getting QR code..."。
需完整打入 `com/google/zxing/`（268 个类）。

**④ 3D 歌词 / 灵动岛**

`LegacyText.pixelCharWidth(char)` 直接调 `FontRenderer.getCharWidth(char)`，
而某些构建里该方法是 `private`。用 ASM 替换调用点 + 反射绕过：

```
改前：invokevirtual FontRenderer.getCharWidth(C)I
改后：invokestatic  LegacyTextPatch.charWidth(LFontRenderer;C)I
```

返回类型必须保持 `int`（后面紧跟 `i2f`，改 float 会 `VerifyError`）。

另外这两个功能默认关闭，需在 ClickGui 开启 `HudOverlay` / `WorldLyrics`。

### 新增文件

```
music-patch/
├── README.md                        完整技术文档（355 行）
├── src/me/sorihiko/dango/
│   ├── augustus/OpenAlContext.java          环境探测（反射版）
│   ├── augustus/OpenAlAudioOutput.java      音频输出（反射版）
│   └── legacy/LegacyTextPatch.java          getCharWidth 访问绕过
└── tools/
    ├── DangoInject2.java                    注入 AugustusModule
    └── PatchLegacyText.java                 替换 getCharWidth 调用
```

### 发布

Release `v1.0.1-musicfix` 附件：
`OpenAugustus-b4.23.3-musicfix.jar`（180.1 MB）

SHA256：`331601cce636458ea8ef8ad93a7385b031816a28b4332361087de8a09e69c9ef`

---

## v1.0.3 — AI 转头录制修复 + 启动加速

### 新增

#### RotationRecorder 强制走 tick 快照（28 字段）

**文件：**
```
src/main/java/net/augustus/modules/misc/RotationRecorder.java
```

**问题：**
录制出来的 `data*` 文件只有 9 个字段：
```
['pitch','playerX','playerY','playerZ','targetX','targetY','targetZ','ticksExisted','yaw']
```
缺少 `movementInput` / `playerState` / `targetState` / `motionX/Y/Z` 等 19 个字段，
AI 转头训练（`AiRotationFeatureExtractor`）用不了。

**根因：**
- `onTick2()` 只在 `frameRecording == false` 时才录制
- `onMouseMove()` 只在 `frameRecording == true` 时录制
- 配置文件里 `FrameRecording` 写的是 `false`，但运行期读到的是 `true`，
  结果 `onTick2()` 直接跳过，`onMouseMove()` 走 `recordRenderFrame` 只录 9 字段

**修复：**
`onTick2()` 无条件调用 `recordTickOrFrame(false)`（走 `recordTickSnapshot`）；
`onMouseMove()` 清空（不再按帧录）。

验证：新录的 6 个文件全部 20 字段（含 `movementInput` / `playerState` / `entityState` / `AI_MOVESPEED`）。

#### RotationRenderer FileDialog 兼容层

**文件：**
```
src/main/java/net/augustus/modules/misc/RotationRendererHook.java   （新增）
```

Android / caciocavallo 下 `new FileDialog().setVisible(true)` 会直接 NPE。
通过 ASM 注入替换 `setVisible` / `getDirectory` / `getFile` 三个调用，
改为从 `augustus/rotation/` 取最新的录制文件。

#### RotationRecorder 启用诊断

**文件：**
```
src/main/java/net/augustus/modules/misc/RotationRecorderDiag.java   （新增）
```

开启 RotationRecorder 时把 rotation 目录状态、加载实体列表、玩家坐标打到聊天栏，
方便确认 findTargetEntity 有没有目标。

#### ArrayList 字体发光

**文件：**
```
src/main/java/net/augustus/utils/render/GlowTextHelper.java   （新增）
src/main/java/net/augustus/modules/render/ArrayList.java
```

- 新增 `Glow`（BooleanValue）与 `GlowStrength`（DoubleValue，默认 60，范围 1-100）
- `GlowTextHelper.drawGlowOnly()` 在文字周围半径 3 内重绘，alpha 随距离衰减

#### AI Settings 分组常显

`KillAura.isAiSettingsGroupVisible()` 改为恒返回 `true`，
切到 LegitTest 后 AI 设置分组也不再消失。

#### RotationRecorder 解锁（出现在 MISC 列表里）

`Module.registerInCategory()` 原来把 `RotationRecorder` 和 `RotationRenderer`
两个都排除，导致 GUI 里根本找不到 RotationRecorder。
现在只隐藏 `RotationRenderer`。

#### RotationUtil 空列表保护

`selectLeastUsedCandidate()` 空列表直接 `get(0)` 会抛 IndexOutOfBoundsException，
改为返回 `null`。

### 修复

#### 启动卡 2 分钟（字体懒加载）

**根因：**
`FontManager.reloadCustomFonts()` 对 `augustus/fonts/` 下**每个** ttf：
```
FontManager.reloadCustomFonts()
  → 17 个字体逐个 computeIfAbsent
    → createFormattedFont()
      → new FormattedUnicodeFontRenderer()
        → 4 次 createUnicodeFont()   // regular/bold/italic/boldItalic
          → addGlyphs(0, 8303)      // 8304 个字形
          → loadGlyphs()            // 全部光栅化
```
**17 字体 × 4 字重 × 8304 字形 = 564,672 个字形**，全部在启动时同步光栅化。
用户实际只用 2 个（ArrayList=Verdana Bold，NameTags=Arial）。

**修复：**
- `FontManager.reloadCustomFonts()` 不再预先构建，只把 `字体名 → File` 记入新增的 `customFontFiles`
- 新增 `FontManager.getOrCreateFormattedFont(String)` 按需构建并缓存
- `NameTags` 两处 `customFormattedFonts.get()` 改为 `getOrCreateFormattedFont()`

**效果：** 启动时字形光栅化从 564,672 → 0；NameTags 首次渲染时才构建 1 个（33,216 字形）。
实测启动跨度从 117 秒降到 16 秒（其余耗时另见下方“待办”）。

#### RotationRecorder 录制时 Gson 无限递归崩溃

**根因：**
`recordTickSnapshot` 把 `movementInput` 整对象丢给 Gson：
```
MovementInputFromOptions → GameSettings → Minecraft → thePlayer → movementInput → ...
```
循环引用，Gson 反射序列化无循环检测，StackOverflow 到 JVM 层变成 `recursive segv. expanding stack`。

**修复：**
`RotationRecorderExclusionStrategy.shouldSkipClass()` 原来的值是 `"net.49pz"`（不存在的类名，
永远返回 false，形同虚设），改为 `net.minecraft.client.settings.GameSettings`，
从源头切断循环引用。

---

---

## v1.0.4 — Geist 4.24.0 移植（WeaponModel / 渲染优化 / 配置迁移）

> 上游：`hao016-debug/openaugustus-b4.23.3` @ `7e2857a`（Geist v4.24.0）
> 详细技术文档见 **[GEIST-PORT.md](GEIST-PORT.md)**。
> 全流程为**纯字节码移植**（无上游源码编译），每一步都经 JDK17 `-Xverify:all` 校验。

### 新增

| 内容 | 说明 |
|---|---|
| **WeaponModel 模块** | 第一/第三人称武器模型替换，含 39 个 `xyz.daikirai.render.weaponmodel.*` 渲染类（RbmModel / PlayerLimbSlicer / WeaponAnimationSet / WeaponSoundEngine / BDM 动作库） |
| **渲染优化包** | `net.augustus.render.optimization.*`（EntityCullingManager / ChunkUpdateBudget / SkyColorCache / VisibleChunkReuse …）+ `RenderOptimization` 模块 |
| **事件系统** | `EventRunTick` / `EventPostTick` / `EventRunGameLoop` / `EventBestClickTiming` 及 4 个 listener，挂到 `Minecraft.runTick` / `runGameLoop` |
| **TimerRangeV3** | 新版延迟模块（`modules/latency/`） |
| **其他新模块** | `Particles`、`PointerESP`、`PrevFallPos`、`AutoReport`、`ClientSettings`、`Radio`（+`RadioStreamThread`） |
| **配置迁移** | `ConfigSchemaMigration` + `ConfigFormatV2` 更新，旧配置自动升级 |
| **Discord RPC** | `DiscordRpcManager` / `DiscordRpcCallbackThread` + `NoDiscordRPC` 模块 |
| **HUD 自定义图片** | HUD `Mode` 新增 `Custom Image`，读 `augustus/pictures/hud/` 下的 png/jpg/jpeg |
| **JOML 1.10.9** | 142 个 `org/joml/*` 类打进 jar（WeaponModel 依赖，FCL classpath 里没有） |

### 修复（移植过程中的兼容问题）

| # | 问题 | 根因 | 修法 |
|---|---|---|---|
| 1 | `NoSuchFieldError: NONE` 启动崩 | geist 的 `ClientHoliday` 是 7 项枚举（含 `NONE`），本仓库 jar 是旧 6 项 | 补 `NONE` 字段 + `<clinit>` 构造 + `$values()` 6→7 |
| 2 | `NoSuchMethodError: VisGraph.setLimitScan` | geist `RenderGlobal` 新增调用 | 补 `limitScan` 字段 + setter |
| 3 | 界面只占屏幕左下角 1/4 | geist `Minecraft` 覆盖掉 `syncWindowSizeWithSurface` / `setInitialDisplayMode` 两处 FCL 校正补丁 | 两方法从旧 jar 克隆回 + `runGameLoop` 开头插调用 |
| 4 | `NoClassDefFoundError: org/joml/Matrix4f` | WeaponModel 依赖 JOML，FCL classpath 无 | joml 1.10.9 的 142 个类打进 jar |
| 5 | `NoSuchMethodError: GL11.glVertexPointer(DoubleBuffer)` 主菜单崩 | geist 把 `RenderUtil.drawRoundedRectGl` 改成顶点数组，但 FCL 的 LWJGLX 兼容层没有 `DoubleBuffer` 重载 | 该两方法换回立即模式实现 |

### 保留的定制（在 geist 版本上重新打回）

`KillAura`（AI 设置常显）、`RotationUtil`（空表保护）、`ModuleConfigStorage`（双写保存）、
`ArrayList`（Glow 字体发光）、`ModuleManager`（5 个自定义模块）、`Augustus`（apiKeys / questManager /
customBackgroundManager / dangoMusic / getUser*）、`Entity` + `RendererLivingEntity`（NameProtect 注入）、
`PlayerUtil`（多模式血量 + readScore）、`ClientHoliday` / `VisGraph` 补全。

### 验证

- 169 个 geist 类 + 全部定制类 JDK17 `-Xverify:all` 加载通过
- 全 jar 反向符号检查：类/字段/方法缺失 **0**
- `ClientHoliday.values()` = 7 项含 `NONE`；`Augustus` 字段/方法运行时行为与旧版一致
- jar `testzip` 无损坏；实机启动到主菜单，`ScaledResolution` 2214×994 / scale 2 正确

### 已知问题

- **其他玩家（大厅 NPC 假人）皮肤显示为白色** —— 日志无 skin/texture 异常，定位中
- `WeaponModel` 要看到模型需额外资源包 `blockdelta-config-assets.zip`（336 MB）放到
  `<游戏目录>/config/model/`（**不要解压**）

---

## v1.0.5 — Geist 4.24.2 移植 + 配置 / 字体修复（2027-01-02）

> 上游：`hao016-debug/openaugustus-b4.23.3` — Geist **b4.24.1**（`706deaf`）与 **b4.24.2**（`v4.24.2-geist`）
> 技术细节与合并记录见 **[GEIST-4.24.2-PORT.md](GEIST-4.24.2-PORT.md)**。
> 本轮仍为纯字节码合并（无上游源码编译），每个改动类均通过 JDK17 `-Xverify:all` 校验。

### 新增 / 更新（Geist 4.24.2 移植）

| 内容 | 说明 |
|---|---|
| **JelloBounce HUD 风格** | `Hotbar` / `PotionHUD` / `Scoreboard` / `TargetHUD` / `Notifications` 五处可选 JelloBounce 外观。新增 `JelloBounceHotbarRenderer`（+3 内部类）、`JelloBouncePotionRenderer`（+2）、`JelloBounceScoreboardRenderer`、`JelloBounceTargetHudMode`、`JelloBounceFont`、`JelloBounceText` 共 11 个类，`assets/augustus/hud/jello/*` 图标资源与 `sfprodisplay-{medium,regular}.ttf` |
| **KillAura AutoBlock Predict2** | hurt-resist 计时、ping 补偿、可选 pre/post block lag；新增 `predictBlocking` / `predictRequireRightClick` / `onPredict2HurtPacket` / `resetPredict2` |
| **HUD 替换整合** | `GuiIngame` 合入 4.24.2 逻辑：JelloBounce Hotbar 生效时隐藏原版 HUD（生命/饥饿/护甲等 `renderPlayerStats`、原版快捷栏、物品提示、动作栏消息），`setRecordPlaying` 把消息转发 `Hotbar.onOverlayMessage` |
| **附魔物品渲染修复** | `RenderItem` 及 9 个内部类同步 4.24.2 版本（修复附魔物品在背包里渲染成黑色方块） |

### 新增 / 更新（Geist 4.24.1 部分移植）

| 内容 | 说明 |
|---|---|
| **通知系统重写** | `Notifications` 支持 Default / Old / Classic / LiquidWave 四种 Style；新增 neo 渲染类（`Anim` / `Ease` / `NeoPalette` / `NeoText` / `NeoTypeface` / `TtfFont`）与 3 套字体（googlesans-flex / materialicons / misans，共 8.9 MB） |
| **配置加固** | `ConfigIntegrityValidator` / `ConfigSerializationException` / `ConfigStorageException`，配置链 try/catch、原子写、旧配置 schema 迁移 |
| **Blur / Shadow 修复** | 边缘渲染、圆角抗锯齿、GL 状态还原（glsl / frag + `BlurShaderRenderer` / `BlurShadowManager` / `SeparableBlurPass` / `RoundRectShader` / `ColorUtil`） |
| **crypto 依赖** | 带入 `ClipboardConfigCodec` 需要的 `net/augustus/vendor/crypto/*` 6 个类（`CustomBase64` 等） |

### 修复

| # | 问题 | 根因 | 修法 |
|---|---|---|---|
| 1 | 加载命名配置后仍带上个配置的参数 / 视觉 | `ConfigFormatV2.shouldLoadProperty` 对模块节点返回 `Module.isLoadFromConfig()`（`M_C`），而 `M_C` 本身是不加载的叶子 → 262 个模块里 245 个 `M_C=false`，加载时整块跳过 | 重写 `shouldLoadProperty`：除 `M_K`（按键，仍受 `ClientSettings.loadKeysFromConfigs` 控制）外全部放行 |
| 2 | 启动慢（固定 ~58 秒空档） | 启动时 29 个字体 + 17 个自定义 ttf 全部 `addGlyphs(0,8303)+addGlyphs("❤")+loadGlyphs()` 同步光栅化 | `UnicodeFontRenderer` 构造器不再加载字形，改到首次 `drawString` 时一次性加载（`glyphsLoaded` 标记） |
| 3 | ClickGui 模块名乱码（上一版「按字符串增量加载」导致） | slick `GlyphPage` 依赖整体排队状态，多次增量 `addGlyphs/loadGlyphs` 与其假设不兼容 | 回到一次性加载，只延后到首次绘制（同上条） |
| 4 | JelloBounce 字体类调 `DynamicFontUtil.ensureGlyphs` 缺方法 | 本地 `DynamicFontUtil` 没有 4.24.2 新增接口 | 补 `ensureGlyphs(String)` 空桩（本地字体仍走懒加载） |
| 5 | `NoSuchMethodError: ModuleSettingsConfigSection.save()V` | 4.24.1 把 `save()` 返回值 void→boolean，定制版「双写」补丁仍调用旧签名 | 加 `save()V` 桥接方法（内部调 `save()Z`） |
| 6 | Radio / CustomBase64Encoder 运行时报 `NoClassDefFoundError` | 4.24.1 的合成构造签名引用 `RadioStreamThreadSynthetic` / `CustomBase64EncoderSynthetic`，这两个类没带进来 | 补进 jar |
| 7 | 启动日志多出 `[Config] Integrity check failed: Duplicate property 'ClientSettings'` | 4.24.1 `reportConfigIntegrity()` 对定制模块误判重复 | 去掉该调用（方法保留） |
| 8 | KillAura 4.24.2 版丢了「AI 设置分组常显」 | geist 版按 `randomizeMode == "AI"` 控制显隐 | 重打 `isAiSettingsGroupVisible() → true` |

### 保留的定制（在 4.24.x 版本上重打）

`KillAura`（AI 设置组常显）、`ModuleManager`（5 个自定义模块）、`Augustus`（apiKeys / questManager / customBackgroundManager / dangoMusic / getUser*）、
`Entity` + `RendererLivingEntity`（NameProtect 注入）、`PlayerUtil`（多模式血量 + readScore）、`ArrayList`（Glow 发光）、
`ModuleConfigStorage`（双写保存）、`ModuleSettingsConfigSection`（allowAll 过滤）、`HolidayDetector` / `renderHalloweenPumpkinOverlay`、
`ClientHoliday.NONE`、`VisGraph.setLimitScan`、`Minecraft` 分辨率校正、`RenderUtil` 立即模式圆角矩形。

### 验证

- JDK17 `-Xverify:all` LOADED：`GuiIngame` / `Hotbar` / `ModuleManager` / `JelloBounceText` / `Radio` / `RadioStreamThread` / `CustomBase64` / `CustomBase64Encoder` / `KillAura`
- 4.24.2 新增/替换类符号闭包：前向 / 反向引用 0 缺失
- 全 jar 引用扫描：缺失类引用 0（JDK 自带类除外）
- jar `testzip` 无损坏，44489 条目，203,613,614 B，SHA-256 `15b6bcdbcf8b6b5a7206c16858935b514eade097f6e57cd94b908a4e7914352a`

### 未移植 / 已知问题

- **4.24.1 的 MCP 桥**（`net/augustus/mcp/*`，19 个类）未移植：桌面 JRE 的 HTTP 服务端点，FCL 上无使用场景。
- **4.24.1 的 Music Player**（`net/augustus/music/*` + `MusicPlayer`，38 个类）未移植：上游用 `javax.sound.sampled`，FCL 的 JRE8 没有可用 mixer；本版继续使用 DangoMusic。
- `net/augustus/vendor/crypto/*` 只带入 `ClipboardConfigCodec` 需要的 6 个类，其余 70 个（在线配置用）未带入。
- 4.24.1 重建基线时未带入的手机端旧补丁（待补）：UNoise4 转头模式、服务器列表 favicon BOM 修复（`ServerIconUtil`）、皮肤签名绕过、MotionBlur 钩子、退出调用 `Augustus.stop()`。
