# Geist 4.24.0 → b4.23.3 移植记录（v1.0.4）

> 把上游 `hao016-debug/openaugustus-b4.23.3` 的 **Geist v4.24.0**
> （commit `7e2857a`，89 个改动文件 → 169 个 class + 4 个资源）
> 移植进本定制版的 `OpenAugustus-b4.23.3.jar`，同时**完整保留**本仓库
> 之前的全部定制补丁。
>
> 全流程是**纯字节码移植**（无上游源码编译）：解析 class → 重映射常量池 →
> 修 StackMapTable / 分支偏移 → 重建 jar → JVM `-Xverify:all` 校验。

---

## 1. 移植范围

### 1.1 直接替换（169 class + 4 资源）

| 分类 | 数量 | 代表 |
|---|---|---|
| 新增模块 | 9 | `WeaponModel`、`Particles`、`PointerESP`、`PrevFallPos`、`RenderOptimization`、`AutoReport`、`ClientSettings`、`Radio`、`TimerRangeV3` |
| 武器模型渲染器（新包） | 39 | `xyz.daikirai.render.weaponmodel.*`（RbmModel / PlayerLimbSlicer / WeaponAnimationSet / WeaponSoundEngine …） |
| 渲染优化（新包） | 7 | `net.augustus.render.optimization.*`（EntityCullingManager / ChunkUpdateBudget / SkyColorCache …） |
| 事件系统 | 8 | `EventRunTick`、`EventPostTick`、`EventRunGameLoop`、`EventBestClickTiming` + 4 个 listener |
| 配置迁移 | 2 | `ConfigSchemaMigration`、`ConfigFormatV2` |
| Discord RPC | 2 | `DiscordRpcManager`、`DiscordRpcCallbackThread` |
| 其他 | 92 | `ModuleManager`、`Minecraft`、`RenderGlobal`、`ESP`、`HUD`、`ArrayList`、`Blur`、`RenderUtil`、`Setting`、`FontRenderer`、`ModelRenderer`、`ModelPlayer`、`ModelBox`、`ItemRenderer`、`RendererLivingEntity`、`Render`、`RenderItem`、`Entity`、`Vec3`、`CustomColors`(OptiFine) … |
| 资源 | 4 | `assets/onyx/shaders/core/weapon_model.{vsh,fsh}`、`assets/rendersystem/impl/box.frag`、`assets/augustus/ChangeLog.txt` |

其中 92 个条目为**替换已有 class**，81 个为**新增 class**。

### 1.2 冲突类：在 geist 版本上重新打回本仓库的定制

| # | 类 | 定制内容 |
|---|---|---|
| 1 | `KillAura` | `isAiSettingsGroupVisible()` → `iconst_1; ireturn`（AI 设置分组常显） |
| 2 | `RotationUtil` | `selectLeastUsedCandidate()` 空表 guard（isEmpty → 返回 null） |
| 3 | `ModuleConfigStorage` | `saveConfig()` 双写 `moduleSettingsConfig.save()` + 失败打印 |
| 4 | `ArrayList` | Glow 功能：新增 `glow` / `glowStrength` 设置、`<init>` 构造、`lambda$onRender$21` 两处 `GlowTextHelper.drawGlowOnly()` 注入 |

### 1.3 第一轮漏掉、第二轮补齐的丢失项

Geist 覆盖了本仓库改过的 class，导致这些定制静默丢失，已逐个补回：

| 类 | 丢失内容 | 补法 |
|---|---|---|
| `ClientHoliday` | geist 源码是 7 项枚举（含 `NONE`），本仓库 jar 里是旧的 6 项 → `NoSuchFieldError: NONE` **启动即崩** | 新增 `NONE` 字段 + `<clinit>` 构造 + `$values()` 数组 6→7 |
| `VisGraph` | geist `RenderGlobal` 调用 `setLimitScan(boolean)`，本仓库版本没有 | 补 `private boolean limitScan` 字段 + `setLimitScan` 方法 |
| `ModuleManager` | 5 个自定义模块字段与实例化 | 补 `throwPearl` / `augustusServer` / `ircChat` / `irc`（插在 `setSortedModules` 前）、`nameProtect`（插在 return 前） |
| `Augustus` | 字段 `apiKeys`/`questManager`/`customBackgroundManager`/`dangoMusic`；方法 `getApiKeys`/`getQuestManager`/`setQuestManager`/`getCustomBackgroundManager`；`getUser*` 的定制实现 | 字段+方法从旧 jar 克隆；`<init>` 末尾补 `apiKeys=new CopyOnWriteArrayList()` 与 `questManager=null`；`initializeClient` 在 `putfield moduleManager` 后插 `dangoMusic=new AugustusModule()`、`putfield backgroundShaderManager` 后插 `customBackgroundManager=new CustomBackgroundManager()` |
| `Entity` | `getDisplayNameString()` 的 `NameProtectHook.replace()` 注入 | 在 `areturn` 前插 `invokestatic` |
| `RendererLivingEntity` | `renderName()` 的 `NameProtectHook.replace()` 注入 | 在 Murderer 后缀之后插 7 字节块 |
| `PlayerUtil` | 定制版 `getPlayerHealthByMode()`（多模式血量）+ `readScore()` 辅助方法 | 从旧 jar 克隆回 |

### 1.4 显示尺寸校正（分辨率只占左下角）

Geist 的 `Minecraft` 覆盖掉了本仓库三处 FCL/Krypton 专用补丁，导致
`displayWidth/displayHeight` 与实际窗口（2214×994）不一致，
`ScaledResolution` 缩成一半，整个 GUI 只画在左下角 1/4 区域。

补回：
- 字段 `startupSizeSyncs`
- 方法 `syncWindowSizeWithSurface()`：启动后最多同步 3 次，读
  `Display.getWidth/getHeight()` → 更新 `displayWidth/Height` →
  `updateFramebufferSize()` → `currentScreen.onResize()` →
  `entityRenderer.updateShaderGroupSize()`
- `runGameLoop()` 开头 `this.syncWindowSizeWithSurface()`（4 字节前缀）
- `setInitialDisplayMode()` 换回定制版（AWT 屏幕尺寸校正 + `setDisplayMode`
  后重读 `Display.getDisplayMode()` 并打 `Initial display size: WxH`）

### 1.5 JOML 依赖（`NoClassDefFoundError: org/joml/Matrix4f`）

`WeaponModel` 及其渲染器依赖 **JOML** 数学库，而 FCL 该版本的 classpath
只有 lwjgl / log4j / jinput / jutils。本 jar 是 fat jar，直接把
`joml-1.10.9` 的 **142 个 `org/joml/*` class** 打进去（先核对 geist 用到的
61 个 joml 成员在 1.10.9 里全部存在）。

### 1.6 LWJGLX 兼容层缺方法（`NoSuchMethodError: glVertexPointer(DoubleBuffer)`）

geist 把 `RenderUtil.drawRoundedRectGl` / `drawRoundedRectOutlineGl` 改写成
顶点数组（`DoubleBuffer` + `GL11.glVertexPointer` + `glDrawArrays`）。
但 FCL 用的是 **LWJGLX**（LWJGL2-on-LWJGL3 兼容层），它的 `GL11` 只有
`Float/Int/ShortBuffer` 三个重载，**没有 `DoubleBuffer` 那个** → 主菜单渲染崩。

处理：这两个方法**换回定制版的立即模式实现**（`glBegin` / `glVertex2d`，
在该环境一直稳定），其余 `RenderUtil` 方法保留 geist 版本。

> 用 lwjglx 源码生成 API 表，把 geist 类里所有 `org/lwjgl` 引用扫了一遍，
> 除这一条外没有其他缺失。

---

## 2. 验证

| 项 | 结果 |
|---|---|
| 分支目标 / StackMapTable 帧偏移落在指令边界 | ✅ 全部通过 |
| JDK17 `-Xverify:all` 加载（169 geist 类 + 定制类 + 4 冲突类） | ✅ 全部 LOADED |
| `ClientHoliday.values()` 运行时测试 | ✅ 7 项含 `NONE`，`valueOf("NONE")` 正常 |
| `Augustus` 运行时测试 | ✅ `apiKeys=[]`、`questManager=null`、`getUsername()=""`、`getUserLevel()=-1` |
| 全 jar 反向符号检查（类/字段/方法） | ✅ 缺失 0（剩余 25 条为继承自 JDK 父类的误报） |
| jar CRC / `zipfile.testzip()` | ✅ 无损坏 |
| 实机启动 | ✅ 到主菜单（分辨率 2214×994 / scale 2 正确） |

### 移植中踩到的 3 个 JVM 校验坑（供后续参考）

1. **本地变量表失效**：插入/替换代码后 `LocalVariableTable` 的 `start_pc`
   越界 → `ClassFormatError: Illegal local variable table start_pc`。
   处理：改动过的方法直接丢弃 `LineNumberTable` / `LocalVariableTable`。
2. **异常处理器栈帧 locals 类型**：`saveConfig` 的 catch 块之后 `locals[4]`
   声明成 `java/lang/Exception` 会与 try 块的 `JsonObject` 冲突
   （`Inconsistent stackmap frames`）→ 该帧要用 `java/lang/Object`。
3. **插入帧会改变后续 relative 帧的语义**：只平移偏移不够，必须把所有帧
   重新按绝对状态展开成 `full_frame` 再编码。

---

## 3. 已知问题

- **其他玩家（大厅 NPC 假人）皮肤显示为白色**：日志无 skin/texture 相关
  异常；已对比 `RendererLivingEntity` / `ModelPlayer` / `ModelRenderer` /
  `Render` / `ESP` / `NameTags`，语义与旧版一致。定位中。
- `WeaponModel` 模块要看到模型还需额外资源包
  `blockdelta-config-assets.zip`（336 MB），放到
  `<游戏目录>/config/model/blockdelta-config-assets.zip`（**不要解压**）。

---

## 4. 移植工具链

`tools/geist-port/` 下是本轮用到的脚本（路径写死为移植时的终端环境，
按需改常量即可复用）：

| 脚本 | 作用 |
|---|---|
| `cputil.py` | 常量池 interning / 指令解码 / 常量池重映射（含 `ldc`→`ldc_w` 加宽） |
| `patch_geist.py` | 4 个冲突类打补丁（KillAura / RotationUtil / ModuleConfigStorage / ArrayList Glow） |
| `patch_rest.py` | 补 `ClientHoliday`/`VisGraph` 之外的丢失项：ModuleManager、Augustus、Entity、RendererLivingEntity、PlayerUtil |
| `fix_ch.py` | `ClientHoliday` 补 `NONE` 枚举常量 |
| `fix_visgraph.py` | `VisGraph` 补 `limitScan` + `setLimitScan` |
| `patch_mc_display.py` | `Minecraft` 补 `syncWindowSizeWithSurface` / `setInitialDisplayMode` |
| `patch_renderutil.py` | `RenderUtil` 两个圆角矩形方法换回立即模式实现 |
| `build_jar3.py` | 重建 jar（`patched/` 覆盖 `geistclass3/`，再覆盖原 jar，新增条目追加） |
| `symcheck.py` | 全 jar 反向符号检查（类/字段/方法是否存在） |
| `lwjglx_api2.py` | 从 lwjglx 源码解析出 API 表，用于检查 `org/lwjgl` 引用是否齐全 |
| `verify_jar.py` | jar 内容逐字节比对 + `testzip` |

**核心思路**：`geistclass3/`（geist 原始 class 树）→ `patched/`（打完定制
补丁的覆盖层）→ 重建 jar。所有帧修复统一走「解析 StackMapTable →
模拟 locals/stack → 全部转 `full_frame` → 重新编码」。
