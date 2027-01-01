# OpenAugustus — 定制版

[![Build](https://github.com/zxcvsd-cvb/OpenAugustus/actions/workflows/build.yml/badge.svg)](https://github.com/zxcvsd-cvb/OpenAugustus/actions/workflows/build.yml)
[![Release](https://img.shields.io/github/v/release/zxcvsd-cvb/OpenAugustus?label=release)](https://github.com/zxcvsd-cvb/OpenAugustus/releases)
[![JDK](https://img.shields.io/badge/JDK-8-orange)](https://adoptium.net/temurin/releases/?version=8)
[![Minecraft](https://img.shields.io/badge/Minecraft-1.8.9-green)](https://www.minecraft.net/)
[![License](https://img.shields.io/badge/license-MIT%20(upstream)-blue)](#%E8%AE%B8%E5%8F%AF%E8%AF%81)

> **本仓库为 OpenAugustus b4.23.3 的二次定制版本。**
> 所有新增 / 修复 / 删除的详细说明请见 **[CHANGELOG-CUSTOM.md](CHANGELOG-CUSTOM.md)**。

### 快速了解本次定制

| 类型 | 内容 |
|---|---|
| ➕ **新增** | NameProtect 模块（从 Zak0 移植）、自定义主菜单图片背景、背景选择持久化、AI 转头训练数据修复、字体懒加载加速启动、**Geist 4.24.0 全套移植**（WeaponModel / 渲染优化 / 事件系统 / 配置迁移 / HUD 自定义图片） |
| 🔧 **修复** | NameProtect 开启不生效、自定义背景不显示、退出后背景重置、配置保存丢失、1.9+ 服务器血量显示、RotationRecorder 录制崩溃、启动卡 2 分钟、移植后启动崩/分辨率错位/JOML 缺失/LWJGLX 缺方法 |
| ➖ **删除** | 视频背景功能（JavaCV/FFmpeg，减少 23 MB）、音乐模块、LOF 视觉主题（导致崩溃已回滚） |

### Geist 4.24.0 移植（v1.0.4）

把上游 `hao016-debug/openaugustus-b4.23.3` 的 **Geist v4.24.0**（`7e2857a`，
89 个改动文件 → 169 class + 4 资源）以**纯字节码方式**移植进本定制版，
并完整保留本仓库的全部定制补丁。

| 类型 | 内容 |
|---|---|
| 新模块 | `WeaponModel`（+39 个武器模型渲染类）、`RenderOptimization`（+7 个渲染优化类）、`TimerRangeV3`、`Particles`、`PointerESP`、`PrevFallPos`、`AutoReport`、`ClientSettings`、`Radio` |
| 新基建 | 事件系统（`EventRunTick` / `EventPostTick` / `EventRunGameLoop` / `EventBestClickTiming`）、`ConfigSchemaMigration`、Discord RPC、`HUD` 自定义图片 |
| 依赖 | 内嵌 **JOML 1.10.9**（142 class，WeaponModel 需要） |
| 修复 | `ClientHoliday.NONE` 缺失、`VisGraph.setLimitScan` 缺失、分辨率错位、`glVertexPointer(DoubleBuffer)` 缺失 |

完整移植记录、验证方式与踩坑见 **[GEIST-PORT.md](GEIST-PORT.md)**。

> `WeaponModel` 要看到模型还需额外资源包 `blockdelta-config-assets.zip`（336 MB），
> 放到 `<游戏目录>/config/model/`（**不要解压**）。

### Geist 4.24.2 移植（v1.0.5）

在 v1.0.4 基线上继续并入上游 **Geist b4.24.1 + b4.24.2**：

| 类型 | 内容 |
|---|---|
| 新增 | **JelloBounce HUD 风格**（Hotbar / PotionHUD / Scoreboard / TargetHUD / Notifications）、**KillAura AutoBlock Predict2**、附魔物品渲染修复、通知系统四风格重写（Default / Old / Classic / LiquidWave） |
| 修复 | 配置加载残留（`ConfigFormatV2.shouldLoadProperty`）、启动慢 58 秒（字形懒加载）、ClickGui 乱码、`ModuleSettingsConfigSection.save()V` 缺失、2 个合成类缺失、AI 设置组常显 |
| 合并 | `GuiIngame` 合入 4.24.2 逻辑：JelloBounce Hotbar 生效时替换原版 HUD，并把动作栏消息转发给 `Hotbar.onOverlayMessage` |

完整记录见 **[GEIST-4.24.2-PORT.md](GEIST-4.24.2-PORT.md)**。

### DangoMusic 音乐插件

本版本接入了 DangoMusic 音乐插件，支持网易云 / QQ 音乐 / 酷狗三音源、
3D 世界歌词、灵动岛、二维码扫码登录。

接入过程中修复了 4 个问题，完整技术文档见 **[music-patch/README.md](music-patch/README.md)**：

| # | 问题 | 根因 |
|---|---|---|
| 1 | 模块不出现 | `AugustusModule` 未被实例化 |
| 2 | 播放无声 | LWJGL 2/3 的 `alcGetCurrentContext` 签名不匹配 |
| 3 | 二维码不显示 | 缺 zxing 库 |
| 4 | 3D 歌词不渲染 | `FontRenderer.getCharWidth` 是 private |

> **重要**：3D 歌词和灵动岛默认关闭，需在 ClickGui → `RENDER` → `DangoMusic`
> 中手动开启 `HudOverlay` 和 `WorldLyrics`。

### 定制修复记录

| 目录 | 内容 |
|---|---|
| [`music-patch/`](music-patch/) | DangoMusic 音乐插件接入（OpenAL 反射兼容、zxing、灵动岛/3D歌词） |
| [`config-patch/`](config-patch/) | 配置系统修复（视觉参数丢失、保存静默失败、jar CRC 损坏、FCL 托盘崩溃） |

### 关于「Augustus 是 MCP 形式」

> 本项目**不是一个单独可执行的 jar 文件**，而是以 **MCP（Model Context Protocol）** 的形式
> 接入 AI 助手工作流。
> 仓库本身仍是完整可编译的 Java 源码（`mvn package` 可出 jar），
> 但推荐通过 MCP 让 AI 直接读写源码、提 PR、触发 CI。
> 详见 **[CI-AND-MCP.md](CI-AND-MCP.md)**。

### 构建工具

仓库自带两个辅助脚本（`tools/`）：

```bash
./tools/check-env.sh    # 环境自检（Java/Maven/依赖/源码完整性，13 项检查）
./tools/build.sh        # 一键构建
```

### 快速构建

```bash
export JAVA_HOME=/path/to/jdk8
export PATH=$JAVA_HOME/bin:$PATH
mvn clean package
# 产物: target/openaugustus-1.0.0.jar
```

> **要求：** JDK **8**（必须）、Maven 3.6+、内存 ≥ 4 GB。
> `libs/augustus-runtime-deps.jar`（55 MB）是必需依赖，不可删除。

### 文档

| 文档 | 内容 |
|---|---|
| [CHANGELOG-CUSTOM.md](CHANGELOG-CUSTOM.md) | 所有新增 / 修复 / 删除的详细说明、根因分析 |
| [GEIST-PORT.md](GEIST-PORT.md) | **Geist 4.24.0 移植记录**（范围、冲突处理、验证、工具链） |
| [CI-AND-MCP.md](CI-AND-MCP.md) | GitHub Actions 构建、分支保护、**MCP 接入配置（推荐方式）** |
| [version/README.md](version/README.md) | 版本清单 JSON 说明与 FCL 安装步骤 |
| [CONTRIBUTING.md](CONTRIBUTING.md) | 贡献指南、提交规范、硬性约定 |
| [music-patch/README.md](music-patch/README.md) | **DangoMusic 音乐插件接入修复**（音频/二维码/3D歌词）|


### Android 使用教程（FCL 启动器）

> 这一版是给 Android 手机跑 FCL（Fold Craft Launcher）定制的。
> 下面三步是**必须**的，否则会崩、会刷贴图、会卡死。

#### 1. 启动器版本要求

**必须使用 FCL 1.3.2.4**。其他版本对 caciocavallo（Java 的 AWT 兼容层）处理不同，
`FileDialog`、字体渲染、托盘图标等几个我们注入过的点行为会变化。

![FCL 版本 1.3.2.4](docs/images/fcl-version.jpg)

#### 2. 打开这三个开关

FCL 设置 → 全局游戏设置 → 勾上：

- ✅ **不检查游戏完整性**
- ✅ **不检查 JVM 兼容性**
- ✅ **不检查模组兼容性**

原因：我们替换过 jar 里的字节码（改了 CRC / 类结构），
完整性检查和 JVM/模组兼容性检查会把 jar 判成“被篡改”直接拦下。

![三个不检查开关](docs/images/fcl-settings.jpg)

#### 3. 渲染器选择 Krypton Wrapper

FCL → 版本设置 → OpenGL实现方式（渲染器） → **Krypton Wrapper（OpenGL 3.1+）**

![OpenGL 渲染器列表](docs/images/fcl-renderer.jpg)

其他选项不要选：

| 选项 | 为什么不选 |
|---|---|
| Holy GL4ES | 仅限旧版 MC，1.8.9 上 GL 版本过低，跑不了大多数 GLSL 背景 shader |
| VirGLRenderer | 需要额外驱动，手机端性能损失大 |
| VGPU | 仅支持 1.17- |
| Kopper Zink | 部分 Mali 驱动不兼容 |
| Freedreno | 仅限 Adreno 6xx（a616-a660），MTK 的 Mali-G57 用不了 |

> 本项目的开发和验证环境：Oppo PKD110 / MT6835（Mali-G57 MC2）/ Android 15 / FCL 1.3.2.4。

#### 4. 内存建议

FCL → 版本设置 → 内存建议不低于 **2048MB**。
首次进入世界（加载字体/资源）会略有停顿，之后正常。

---

### 功能使用

**自定义主菜单背景：**
1. 把图片（`png`/`jpg`/`jpeg`/`bmp`/`gif`）放进
   `<游戏目录>/Augustus/gui/background/`
2. 游戏内：`Client 菜单 → Background 标签页 → 第一行 Custom: xxx`
3. 点击循环切换，选择自动保存（`.selection.txt`），重启保持

**NameProtect：**
`Client 菜单 → Misc → NameProtect`，开启后设置替换名称。

**AI 转头（KillAura）：**
1. `ClickGui → COMBAT → KillAura`，打开（M_T = true）
2. 同一模块内找到 `Randomize` 下拉框，从 `None` 改成 **`AI`**
3. `Model` 可选 `augustus-default` / `augustus-targeted` / `augustus-aggressive` / `augustus-advanced`
4. 保存配置（点 Save，不要直接杀后台）

> 注意：`Randomize=None` 时 AI 模型不会参与任何运算。
> 另外 `AISettings` 分组已改为**常显**，切到 LegitTest 也不会消失。

**AI 转头训练录制（RotationRecorder）：**
1. `ClickGui → MISC → RotationRecorder` 打开
2. 默认强制按 tick 录制（28 字段快照，包含 `movementInput` / `playerState`）
3. 录制文件在 `<游戏目录>/augustus/rotation/data<时间戳>`
4. 训练脚本在 `Download/openaug/ai-train/`

---

# OpenAugustus

Complete, compilable, semantically cleaned pure-Java (JDK 8) source reconstruction of **Augustus b4.23.3** (Minecraft 1.8.8/1.8.9 + OptiFine HD U M5 + ShadersMod + Baritone 1.2.19 + WDL 1.8.9 + JLayer 1.0.1 + TheAltening + ViaVersion 5.7.1 / ViaBackwards / ViaRewind / ViaAprilFools / ViaLegacy + ElectricLauncher).

All runtime bytecode, JNIC native methods (`client_jnic.dll` and `launcher_jnic.dll`), embedded resources, runtime dependencies, server-pushed encryption keys, post-auth client initializations, and obfuscated/decompiled source artifacts have been restored to clean, readable Java (`4,884` source files, `0` obfuscated packages, classes, fields, methods, `$` inner-class files, or `varN`/`labelN` locals). The original offline vendor/launcher/backend entrypoints (`ElectricLauncherMain`, `LauncherBootstrap`, `EncryptedClassLoader`, `AugustusServerClient`, `AugustusServerHandler`, `OnlineConfigManager` under `net.augustus.vendor.*`) are preserved in compilable form for reference while kept statically unreachable from `Start`/`Main`.

## Backup Mirror (Anti-DMCA)

> [!IMPORTANT]
> **Save / bookmark the anti-DMCA backup mirror:** https://deobf.su/yxzero/openaugustus
>
> Please bookmark this mirror — if this GitHub repository is ever taken down, the full source and future updates will remain available at https://deobf.su/yxzero/openaugustus.

---

## Project Layout

```text
openaugustus/
├── pom.xml                                        # Maven project (JDK 8)
├── libs/
│   └── augustus-runtime-deps.jar                  # Bundled third-party runtime libraries
└── src/main/
    ├── java/                                      # 4,884 clean Java source files (zero obf/ dirs or $ files)
    │   ├── Start.java                             # Local client launcher entrypoint
    │   ├── net/minecraft/                         # Minecraft 1.8.8/1.8.9 (1,583 files, MCP-mapped, inner classes re-nested)
    │   ├── net/augustus/                          # Augustus b4.23.3 client & modules (1,962 files)
    │   │   ├── modules/                           # Combat, Movement, World, Render, Player, Legit, Latency, Misc, Fun & modes
    │   │   ├── settings/                          # Setting types, options, properties & serialization
    │   │   ├── events/                            # EventManager, 68 DietrichEvents2 events & listener interfaces
    │   │   ├── commands/                          # Command dispatcher & 30 client commands
    │   │   ├── clickgui/, ui/, font/, render/     # ClickGUI, menus, unicode fonts, shaders & HUD rendering
    │   │   ├── cosmetics/                         # MoreCosmetics, GeckoLib models & Molang parser/AST
    │   │   ├── config/, quests/, ai/, viaversion/, utils/  # Configs, quests, ONNX rotation, ViaVersion & helpers
    │   │   └── vendor/                            # Restored ElectricLauncher, auth packets, crypto & server stack (341 files)
    │   ├── net/optifine/                          # OptiFine HD U M5 + ShadersMod (358 files)
    │   ├── baritone/                              # Baritone 1.2.19 (324 files)
    │   ├── wdl/                                   # World Downloader 1.8.9 (103 files)
    │   ├── javazoom/                              # JLayer 1.0.1 MP3 decoder/player (71 files)
    │   ├── com/thealtening/, org/json/            # TheAltening auth & json-simple (26 files)
    │   ├── net/raphimc/                           # ViaLegacy (362 files)
    │   └── net/labymod/, net/lenni0451/, net/arikia/, ...
    └── resources/                                 # Assets (fonts, shaders, sounds, capes, cosmetics, packs, ViaVersion data, ONNX natives)
```

---

## Building

Requires **JDK 8** (with JavaFX `jfxrt.jar` for `ElectricLauncher`) and **Maven 3.x**:

```bash
mvn compile
```

The project compiles cleanly to `target/classes` (`6,229` compiled classes, zero `native` JNIC dependencies).

### Offline vs. Server-Backed Features

All local gameplay, ClickGUI, local & encrypted `.json` configs, custom capes, self cosmetics, shaders, Baritone, WDL, and multi-version protocol translation (`1.7.2`–`1.21.11` via ViaVersion/ViaLegacy) run fully offline.

Only features backed by `connect.electriclauncher.de:1338` are intentionally disconnected:
- Cloud config browser/upload (`OnlineConfigManager`)
- Augustus IRC / AquaMessenger (`AquaMessengerClient`)
- Other-player Augustus tags/cosmetics sync
- Server-pushed daily quests (`QuestManager`) and Augustus account rank/EP/level (`ClientUserProfile`)

---

## Protection Analysis & How Each Layer Was Defeated

Augustus b4.23.3 uses a multi-layer protection stack combining an encrypted in-memory classloader, Zelix KlassMaster (ZKM), JNIC native compilation, a custom mTLS/RSA/AES-256-GCM backend protocol, silent anti-crack sabotage, and residual obfuscated identifiers/ZKM scaffolding after bytecode decompilation. Below is each mechanism and how it was dismantled.

### 1. Encrypted In-Memory Client Archive (`ElectricLauncher` / `EncryptedClassLoader`)

- **Protection:** The client JAR is never written to disk in plaintext. `ElectricLauncher` authenticates over TLS, fetches and decrypts the archive in memory (`ClientArchiveHolder`, custom `AesCrypto` and `ByteRotator`), and loads classes through `EncryptedClassLoader` using hex-named encrypted entries alongside bundled streaming-ZIP dependencies (`csize = 0` data descriptors).
- **Defeat:** Captured live HotSpot 8 process memory dumps in the main menu and in-world. Extracted the full decrypted client bytecode (`6,122` classes) and third-party libraries directly from process memory, including stream-decompressing `csize = 0` ZIP local file headers to recover 16 classes that standard central-directory carvers miss (notably `UserConnectionViaAPI`, `StructuredDataTypeBase`, and `FlowSequenceEndToken` required by ViaVersion).

### 2. Zelix KlassMaster (ZKM) Bytecode Obfuscation

- **Protection:** Both the client and launcher jars were heavily obfuscated with ZKM:
  - Global and per-class `invokedynamic` call-site obfuscation (`net/4p`, `net/4r`, `net/4x` and `launcher/4e`, `launcher/4j`, `launcher/4s`)
  - DES-encrypted string and numeric constant tables initialized in `<clinit>`
  - Inter-procedural 64-bit call-site key propagation (`long` and split `short`/`int`/`char` parameters XORed with per-class constants)
  - Control-flow flattening (state-machine dispatch loops), static opaque predicates, and synthetic exception handlers
  - Identifier renaming across classes, fields, and methods
- **Defeat:** Built a custom ASM-based deobfuscation pipeline to statically resolve every layer:
  1. Propagated inter-procedural ZKM call-site keys across the call graph.
  2. Decrypted all DES string, integer, and long constant tables and inlined them at call sites.
  3. Resolved both global and per-class local `invokedynamic` sites back to direct `INVOKE*` / `GET*` / `PUT*` instructions.
  4. Unflattened control-flow state machines, folded static opaque predicates, and stripped dead exception handlers.
  5. Remapped Minecraft 1.8.8/1.8.9, OptiFine, Baritone, and named Augustus modules/settings before decompiling with Vineflower/Fernflower.

### 3. JNIC Native Compilation (`client_jnic.dll` & `launcher_jnic.dll`)

- **Protection:** `50` sensitive methods (`27` in the client — including rotation/movement modes, core module helpers, and `AugustusServerHandler` — plus `23` in `ElectricLauncher`) were compiled to x64 native code via JNIC into two DLLs (~18 MB client, ~11.5 MB launcher) unpacked at runtime by `dev.jnic.*.JNICLoader`. Several of these classes were *hybrid* ZKM+JNIC classes whose native `<clinit>` initialized ZKM DES/shift/local-Indy tables in native code.
- **Defeat:**
  1. Extracted both unwrapped JNIC DLLs directly from the dump/resources (neither DLL used native virtualization or anti-dump protection).
  2. Built IDA Pro databases annotated with custom JNI struct/vtable headers (`jni_ida.h`) and resolved every global `jclass`, `jmethodID`, and `jfieldID` handle table.
  3. Used **Unicorn x64 CPU emulation** to run native `<clinit>` routines and extract the exact hybrid ZKM DES keys, shift tables, and local-Indy dispatch mappings.
  4. Lifted all `50` native methods back into verified 1:1 pure Java implementations and removed the JNIC loader stubs and `.dat` DLL blobs completely.

### 4. Custom mTLS / RSA / AES-256-GCM Transport & Server-Pushed Config Key

- **Protection:** `AugustusServerClient` establishes a mutual-TLS connection (`client.p12` + `truststore.jks`) to `connect.electriclauncher.de:1338`, decodes matrix-obfuscated RSA keys (`VendorRsaKeyStore` / `RsaKeyMatrixCodec`), and derives AES-256-GCM session keys. Crucially, the **32-byte AES-256 key** used to encrypt/decrypt user `.json` configs and clipboard exports is **not stored in the bytecode**: `ModuleConfigStorage.aesKey` initializes to a dummy key in `<clinit>`, and the server only pushes the real key after authentication via `ConfigEncryptionKeyPacket` (writing it to `ModuleConfigStorage.aesKey` and `ClipboardConfigCodec.aesKey`).
- **Defeat:** Because `ConfigEncryptionKeyPacket` had not yet populated the key in the menu dump, diffing every static `byte[]` mirror across all `5,506` loaded `net/*` classes between the menu dump and the in-game dump pinpointed the exact `byte[32]` heap object (`ModuleConfigStorage.aesKey` / `ClipboardConfigCodec.aesKey`). Embedding the recovered key restored full decryption and saving of encrypted Augustus configs.

### 5. Silent Anti-Crack Sabotage & Auth-Gated Initialization

- **Protection:** Rather than crashing immediately when unauthenticated, Augustus ships subtle sabotage stand-ins and gates core local subsystems inside the post-auth packet handler (`AuthSuccessPacket` in `AugustusServerHandler`):
  - **Sabotaged rotation helper (`YawPitchHelper` → `PlayerRotationHandler`):** Before auth, `Augustus.yawPitchHelper` uses `YawPitchHelper`, which wraps yaw to `[-360, 360)` instead of `[-180, 180)`, inverts the sync condition on `S08PacketPlayerPosLook`, ignores yaw `>= 500`, and omits the rotation callback.
  - **Sabotaged mouse wheel tracker (`ScaledMouseWheelTracker` → `MouseWheelTracker`):** Before auth, `Augustus.mouseWheelTracker` multiplies `Mouse.getDWheel() * 4` and overwrites instead of accumulating.
  - **Auth-gated subsystems:** ViaVersion / ViaBackwards / ViaRewind / ViaAprilFools / ViaLegacy (`ViaAugustus.initialize`), Alt Manager skin preloading (`MinotarAvatarCache.preloadAccountAvatars`), and `alarm.ogg` extraction only ran after `AuthSuccessPacket`.
  - **Killswitches & timestamp traps:** `AntiSamplerGuard` can swap the real RNG (`DefaultRandomGenerator`) for a constant-value sabotage RNG (`DeterministicRandomProvider`); `LicenseTimestampStore.timestampBytes` checks a 6-day launch timestamp injected by the launcher into `assets/augustus/pictures/logo_64x64.png` across 45 modules; `VendorSessionTicker` ties tick execution to backend heartbeats.
- **Defeat:** Compared live `Augustus` singleton fields in both memory dumps against the decompiled startup path and audited every branch of `AugustusServerHandler`:
  - Initialized `PlayerRotationHandler`, `MouseWheelTracker`, `MinotarAvatarCache.preloadAccountAvatars`, `alarm.ogg` extraction, and async `ViaAugustus.initialize` directly in `Augustus.initializeClient` (also fixing a static-init ordering bug in `ViaLegacyGameProfileFetcher`).
  - Added a standalone timestamp fallback in `ProtectorManager.readTimestampHeader` when the launcher-injected `logo_64x64.png` timestamp resource is absent.
  - Decoupled non-vendor gameplay tick logic from `VendorSessionTicker` into `Minecraft.java` and verified via full static bytecode reachability analysis that all offline vendor/launcher/backend entrypoints (`ElectricLauncherMain`, `LauncherBootstrap`, `EncryptedClassLoader`, `AugustusServerClient`, `AugustusServerHandler`, `OnlineConfigManager`) remain **0** reachable paths from `Start`/`Main`.

### 6. Source Cleanup & Semantic Remapping

- **Artifacts:** After bytecode deobfuscation and decompilation, the source still contained dead ZKM key parameters (`long`/`short`/`int`/`char` call-site keys), unused `HashMap(13)` caches, `a(byte[])` decoders, flow-guard stubs, obfuscated packages/identifiers (`net.augustus.obf`, `baritone.obf`, `C_*`/`B_*`/`L_*`/`f_4*`/`m_4*`), `varN`/`labelN` decompiler locals, and `914` flattened `$` inner-class files.
- **Defeat:**
  1. Ran whole-program ASM liveness analysis + a `javac` AST pass to strip all proven-dead ZKM parameters, key expressions, caches, decoders, and `ZkmNameMapper`.
  2. Renamed and relocated all `2,064` obfuscated classes, `18,915` fields, and `16,727` method override groups to clean semantic/upstream packages and names via `javac` AST refactoring.
  3. Replaced decompiler locals/labels/casts/bridges and re-nested all `914` `$` inner classes back into their enclosing files.
  4. Verified exact behavior against the baseline classes via ASM bytecode equivalence checking and differential runtime tests.

---

## 许可证

本项目基于 **OpenAugustus**（上游作者所有）进行二次定制。

| 项目 | 说明 |
|---|---|
| 上游代码 | 版权归 OpenAugustus 原作者所有 |
| 本次定制部分 | 遵循上游原有许可 |
| 修改内容 | 见 [CHANGELOG-CUSTOM.md](CHANGELOG-CUSTOM.md) |

**使用限制：**

本客户端仅供**个人学习与技术研究**使用。请勿用于：

- 商业用途 / 付费分发
- 任何违反 Minecraft EULA 的行为
- 在公开服务器上作弊影响他人游戏体验

因使用本项目产生的任何后果（包括但不限于账号封禁、数据丢失、法律纠纷）由使用者自行承担。

若上游作者认为本仓库不当，请提 Issue 联系，会立即处理。
