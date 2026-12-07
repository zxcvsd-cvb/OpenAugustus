# 版本清单（version JSON）与 FCL 安装

本目录存放 Minecraft 启动器所需的**版本清单 JSON**。

```
version/
└── OpenAugustus-b4.23.3.json      7,752 字节
```

---

## 1. 这个 JSON 是什么

Minecraft 启动器（官方 / FCL / HMCL / PCL）通过版本清单 JSON 得知：

| 字段 | 本仓库的值 | 作用 |
|---|---|---|
| `id` | `OpenAugustus-b4.23.3` | 版本标识，须与目录名一致 |
| `mainClass` | `net.minecraft.client.main.Main` | 游戏主类 |
| `assets` | `1.8` | 资源索引版本 |
| `javaVersion` | `jre-legacy` / **majorVersion 8** | 要求 JDK 8 |
| `libraries` | 8 项 | 运行时依赖（LWJGL、jinput、log4j） |
| `arguments.game` | `--username` / `--gameDir` / ... | 传给游戏的参数模板 |
| `arguments.jvm` | `-Djava.library.path` / `-cp` | 传给 JVM 的参数模板 |

### libraries 明细

| 库 | 用途 |
|---|---|
| `net.java.jinput:jinput:2.0.5` | 手柄/输入设备 |
| `net.java.jutils:jutils:1.0.0` | jinput 依赖 |
| `org.lwjgl.lwjgl:lwjgl:2.9.4-nightly-20150209` | OpenGL 封装 |
| `org.lwjgl.lwjgl:lwjgl_util:2.9.4-nightly-20150209` | LWJGL 工具类 |
| `lwjgl-platform:...:natives-linux` | LWJGL 本地库 |
| `jinput-platform:2.0.5:natives-linux` | jinput 本地库 |
| `log4j-api:2.0-beta9` | 日志 API |
| `log4j-core:2.0-beta9` | 日志实现 |

> `libs/augustus-runtime-deps.jar` **不在此 JSON 中**，因为它由启动器通过
> `classpath` 直接加载，而非自动下载。

---

## 2. 标准目录结构

```
.minecraft/
├── assets/                                  # 资源（1.8 索引，约 115 MB）
├── libraries/                               # 上述 8 个库
└── versions/
    └── OpenAugustus-b4.23.3/
        ├── OpenAugustus-b4.23.3.json        # ← 本目录提供的文件
        ├── OpenAugustus-b4.23.3.jar         # ← Release 下载的 jar
        ├── Augustus/gui/background/        # 自定义背景目录
        │   ├── .selection.txt              # 选择持久化（自动生成）
        │   └── *.png / *.jpg
        ├── config/
        ├── logs/
        └── options.txt
```

---

## 3. FCL 安装步骤（Android）

### 3.1 手动安装

```bash
# 1. 创建版本目录
mkdir -p /storage/emulated/0/FCL/.minecraft/versions/OpenAugustus-b4.23.3

# 2. 放入版本清单
cp version/OpenAugustus-b4.23.3.json /storage/emulated/0/FCL/.minecraft/versions/OpenAugustus-b4.23.3/

# 3. 放入 jar（从 Release 下载）
cp openaugustus-1.0.0.jar /storage/emulated/0/FCL/.minecraft/versions/OpenAugustus-b4.23.3/OpenAugustus-b4.23.3.jar

# 4. 创建背景目录
mkdir -p /storage/emulated/0/FCL/.minecraft/versions/OpenAugustus-b4.23.3/Augustus/gui/background
```

### 3.2 在 FCL 中启动

1. 打开 FCL，进入**版本列表**，应出现 `OpenAugustus-b4.23.3`
2. 点击该版本，进入**设置**
   - **Java 版本**：选择 **JRE 8**（必须）
   - **渲染器**：`Krypton Wrapper`（推荐）或 `gl4es`
   - **内存**：建议不低于 2048 MB
3. 返回后点击**启动**

### 3.3 关键环境要求

| 项目 | 要求 | 原因 |
|---|---|---|
| Java | **8**（`jre-legacy`） | `javaVersion.majorVersion = 8`；源码 target 1.8 |
| CPU 架构 | **arm64** | 已在 aarch64 验证；x86 需自行适配 |
| 渲染器 | Krypton / gl4es（GLES → GL 3.1） | 手机 GPU 无桌面 OpenGL |
| 内存 | 不低于 2048 MB | 1,922 资源 + 7,847 类 |

> **注意：Java 版本必须为 8。** 若启动器默认选了 JRE 17/21，会因模块系统限制
> （`-Xbootclasspath` 被移除）导致启动失败。

---

## 4. 自定义背景

```bash
# 图片放入（支持 png/jpg/jpeg/bmp/gif）
cp my-background.jpg /storage/emulated/0/FCL/.minecraft/versions/OpenAugustus-b4.23.3/Augustus/gui/background/
```

游戏内操作：
```
Client 菜单 → Background 标签页 → 第一行「Custom: xxx」→ 点击循环切换
```

选择会写入 `.selection.txt`，重启后自动恢复。

---

## 5. 校验文件完整性

```bash
# macOS / Linux
shasum -a 256 openaugustus-1.0.0.jar

# Windows
certutil -hashfile openaugustus-1.0.0.jar SHA256
```

Release `v1.0.0-custom` 的 jar：

```
SHA256: 5c8a31c93c4d6235f2e7785eabb61c0f7d70b3e1e1944e16feb1e8b73bcfe6c4
大小:   86.3 MB
```

---

## 6. 常见问题

### 版本列表里看不到 OpenAugustus

- 确认 JSON 文件名与目录名**完全一致**：`OpenAugustus-b4.23.3.json`
- 确认 JSON 位于 `versions/OpenAugustus-b4.23.3/` 目录**内**，而非平级目录
- 校验 JSON 是否合法：`python3 -c "import json;json.load(open('OpenAugustus-b4.23.3.json'))"`

### 启动报 `UnsupportedClassVersionError`

Java 版本不对。在启动器版本设置里改选 **JRE 8**。

### 启动黑屏 / 崩溃在 `OpenGlHelper.initializeTextures`

日志里若有：
```
java.lang.NoClassDefFoundError: Could not initialize class com.sun.jna.Native
```
这是启动器环境的 JNA 缺失，**不影响进入主菜单**（oshi 读取 CPU 信息失败后会降级）。

### 主菜单没有背景

1. 确认图片在 `Augustus/gui/background/`（不是 `nyxclient/`）
2. 进入 `Client 菜单 → Background`，点击第一行切换到你的图片
3. 该行应显示 `Custom: 你的文件名`（选中时为绿色）

---

*本文件随版本清单一起维护。*
