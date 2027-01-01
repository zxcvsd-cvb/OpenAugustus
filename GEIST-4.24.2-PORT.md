# Geist 4.24.1 / 4.24.2 → b4.23.3 续移植记录（v1.0.5）

> 在 v1.0.4（Geist 4.24.0 移植）的基础上，继续并入上游
> `hao016-debug/openaugustus-b4.23.3` 的 **b4.24.1**（`706deaf`）与 **b4.24.2**（`v4.24.2-geist`）
> 以及 2026-12-31 ～ 2027-01-02 的配置 / 字体修复。
> 全程仍为**纯字节码合并**（无上游源码编译）：逐类解析 → 重映射常量池 →
> 修 StackMapTable / 分支偏移 → JDK17 `-Xverify:all` 校验 → 重建 jar。

---

## 1. Geist 4.24.1 增量（已并入）

上游 4.24.1 共 71 个文件改动。本版**并入 62 个路径中的非音乐部分**：

| 类别 | 内容 |
|---|---|
| 通知系统重写 | `Notifications`（Default / Old / Classic / LiquidWave 四种 Style）、`OldNotification`（退役）、`NotificationManager`、`HudNotification`、`NotificationLevel`、`GuiIngameHook`；新增 neo 渲染 6 类（`Anim` / `Ease` / `NeoPalette` / `NeoText` / `NeoTypeface` / `TtfFont`）+ 3 套 ttf（googlesans-flex / materialicons / misans） |
| 配置加固 | 新增 `ConfigIntegrityValidator` / `ConfigSerializationException` / `ConfigStorageException`；`ConfigManager` / `JsonConfigFile` / `JsonFileStorageHandler` / `ConfigFormatV2` / `ConfigSchemaMigration` / `ModuleSettingsConfigSection` 等更新 |
| Blur / Shadow 修复 | `alphaBlur` / `alphaBlur2` / `boxShadow` / `boxShadow2` / `gaussian` / `roundrect` 等 glsl / frag + `BlurShaderRenderer` / `BlurShadowManager` / `SeparableBlurPass` / `RoundRectShader` / `ColorUtil` |
| crypto 依赖 | `ClipboardConfigCodec` 需要的 `net/augustus/vendor/crypto/*` 6 个类（`CustomBase64*` / `PaddedAesCipher` 等） |
| 其它 | `ModuleManager.registerOrphanedConfigModules()` 自愈、`Augustus.reportConfigIntegrity()`（不调用）、`ModuleSettingsConfigSection` 补 `save()V` 桥接 |

### 重新打回的定制（4.24.1 覆盖到的冲突类）

| 类 | 保留的定制 |
|---|---|
| `Augustus` | `apiKeys` / `questManager` / `customBackgroundManager` / `dangoMusic` / `getApiKeys` / `getQuestManager` / `setQuestManager` / `getCustomBackgroundManager` / `getUser*` |
| `ModuleManager` | `throwPearl` / `augustusServer` / `ircChat` / `irc` / `nameProtect` 五个自定义模块字段与初始化 |
| `ModuleConfigStorage` | `saveConfig()` 双写 `moduleSettingsConfig.save()`（现经 `save()V` 桥接调用） |
| `ModuleSettingsConfigSection` | `allowAll` 过滤（配置保存不被 integrity 阻断）；`requireIntegrity` 只报告不阻断；`deserializeObject` 接入 `ConfigSchemaMigration.migrate` |
| `EntityRenderer` | 直接用 v1.0.4 版本（4.24.1 只多了音乐钩子） |

### 未并入（跳过）

- `net/augustus/mcp/*`（19 类）：MCP bridge，桌面 JRE 的 HTTP 服务端点，FCL 上无使用场景
- `net/augustus/music/*`（33 类）+ `net/augustus/modules/misc/MusicPlayer`（5 类）：上游用 `javax.sound.sampled`，FCL 的 JRE8 无可用 mixer；本版继续用 DangoMusic
- `net/augustus/vendor/crypto/*` 其余 70 个类（在线配置用）

---

## 2. Geist 4.24.2 增量

相对 4.24.1 基线，4.24.2 改了 24 个条目、新增 36 个条目：

### 替换（24）

| 分类 | 类 |
|---|---|
| KillAura | `KillAura`（AutoBlock Predict2） |
| JelloBounce HUD | `Hotbar`、`PotionHUD`、`Scoreboard`、`TargetHud`、`Notifications`（+`DefaultGeometry` / `OldGeometry`）、`GuiIngameHook`、`HudNotification`、`NotificationManager`、`notifications/neo/Ease` |
| 附魔物品 | `RenderItem` + 8 个内部类（`DefaultItemMeshDefinition*` / `ValueCallable*`） |
| 字体 | `DynamicFontUtil`（本地补 `ensureGlyphs(String)` 空桩） |
| 资源 | `assets/augustus/ChangeLog.txt` |

### 新增（36）

- 类：`JelloBounceTargetHudMode`、`hotbar/JelloBounceHotbarRenderer`（+`$1` / `$BarAnimation` / `$StatusCard`）、
  `jello/JelloBouncePotionRenderer`（+`$1` / `$PotionRow`）、`jello/JelloBounceScoreboardRenderer`、
  `render/JelloBounceFont`、`render/JelloBounceText`
- 资源：`assets/augustus/fonts/sfprodisplay-{medium,regular}.ttf`、`assets/augustus/hud/jello/*`（图标 svg/png + 通知图 + ATTRIBUTION）

### KillAura Predict2

- 整类替换为 4.24.2 版，保留本地定制：`isAiSettingsGroupVisible()` 重打为 `iconst_1; ireturn`
- 新方法：`predictBlocking` / `predictRequireRightClick` / `onPredict2HurtPacket` / `resetPredict2`
- 符号检查：前向 + 反向引用 0 缺失（闭包只有 `KillAura` 本类）

### GuiIngame 合并（JelloBounce Hotbar 替换原版 HUD）

4.24.2 的 `GuiIngame` 在 `renderGameOverlay` 开头计算：

```
boolean jelloHotbarActive = moduleManager != null && moduleManager.hotbar.shouldReplaceVanillaHud();
```

并在 4 处跳过原版 HUD：`renderPlayerStats`（生命/饥饿/护甲）、原版快捷栏块（`gameIsSurvivalOrAdventure` 后）、
物品提示（`antiStrike.shouldHideTooltips` 后）、动作栏消息（`recordPlayingUpFor`）；
`setRecordPlaying` 尾部把消息转发 `Hotbar.onOverlayMessage(str, playing)`。

本仓库的 `GuiIngame` 带有本地定制（`HolidayDetector` / `renderHalloweenPumpkinOverlay`），因此没有整类覆盖，而是**在本地类上补字节码**：

| 改动 | 细节 |
|---|---|
| 新局部槽 11 | `renderGameOverlay` 开头插 25 字节计算 `jelloHotbarActive`（`max_locals` 11 → 12） |
| 4 处跳过 | 在 4 个原分支后各插 `iload 11; ifne <同目标>`（5 字节）：`shouldDrawHUD`、`gameIsSurvivalOrAdventure`、`shouldHideTooltips`、`recordPlayingUpFor` |
| 分支重定位 | 63 条分支偏移重新计算（本方法无 switch / 异常表） |
| StackMapTable | 全量转 `full_frame`：48 帧（原 46 + 新 2，新帧 @45 / @46 对应 `ifnull` 分支），所有后续帧 locals 追加 `Int` |
| setRecordPlaying | 尾部插 17 字节：`if (moduleManager != null) hotbar.onOverlayMessage(str, playing);`（`max_stack` 2 → 3，新帧 @33） |
| LineNumberTable | 改动过的两个方法丢弃（偏移已失效） |

> 踩坑：`getstatic` 后判空必须用 `ifnull`（0xc6），用 `ifeq` 会得到
> `VerifyError: Bad type on operand stack`；方法开头新增分支必须为两个分支目标（@45 / @46）补帧，
> 否则报 `Expecting a stackmap frame at branch target`。

---

## 3. 本轮的配置 / 字体修复（2026-12-31）

### 3.1 配置加载残留（ConfigFormatV2.shouldLoadProperty）

- 根因：命名配置加载的过滤谓词 `shouldLoadProperty` 对模块节点与 Setting 节点返回 `Module.isLoadFromConfig()`（即 `M_C`），
  而 `M_C` 自身是不加载的叶子（只放行 `M_T` / `M_K`）→ `Modules_Settings.json` 里 262 个模块有 245 个 `M_C=false`，
  加载命名配置时整块模块被跳过 → 开关/参数保持上一份配置的值。
- 修法：重写 `shouldLoadProperty` → 除 `M_K`（按键，仍受 `ClientSettings.loadKeysFromConfigs` 控制）外全部返回 `TRUE`。

### 3.2 启动慢 ~58 秒（UnicodeFontRenderer 字形懒加载）

- 根因：启动时 29 个字体对象 + 17 个自定义 ttf（46 次）都要 `addGlyphs(0,8303) + addGlyphs("❤") + loadGlyphs()`，
  每次 0.7～2.1 秒。
- 修法：`UnicodeFontRenderer` 两个构造器不再加载字形；新增 `glyphsLoaded` 标记 + `ensureGlyphs()V`，
  在 `drawString` 开头只做一次（与旧代码完全相同的一次性加载，仅延后到首次绘制）。
- 中间版本曾试过「按字符串增量 addGlyphs+loadGlyphs」，会破坏 slick `GlyphPage` 打包状态导致 ClickGui 乱码，
  已改成现在这个「一次加载、只延后」的版本。

### 3.3 4.24.2 字体兼容

- `JelloBounceText` 会调 `DynamicFontUtil.ensureGlyphs(String)`；本地 `DynamicFontUtil` 没有这个接口
  → 补了一个空的 `ensureGlyphs(String)`（1 字节 `return`），本地字体仍走懒加载。

---

## 4. 验证

| 项 | 结果 |
|---|---|
| JDK17 `-Xverify:all` 加载 | ✅ `GuiIngame` / `Hotbar` / `ModuleManager` / `JelloBounceText` / `Radio` / `RadioStreamThread` / `CustomBase64` / `CustomBase64Encoder` / `KillAura` |
| 4.24.2 类符号闭包 | ✅ 前向 / 反向 0 缺失 |
| 全 jar 缺类引用扫描 | ✅ 0（新增登记两个合成类后） |
| jar 完整性 | ✅ `zipfile.testzip()` None，44489 条目 |
| 产物 | 203,613,614 B，SHA-256 `15b6bcdbcf8b6b5a7206c16858935b514eade097f6e57cd94b908a4e7914352a` |

---

## 5. 未带入 / 待办

- 4.24.1 的 MCP 桥（19 类）与 Music Player（38 类）→ 见上，主动跳过
- 4.24.1 重建基线时未带入的手机端旧补丁（待补）：
  1. UNoise4 转头模式（38 个 `unoise4/*` 类 + KillAura 选项 / RotationUtil 分支 / Entity sync）
  2. 服务器列表 favicon BOM 修复（`ServerIconUtil` + `ServerListEntryNormal` / `AccountManagerScreen`）
  3. 皮肤签名绕过（`YggdrasilMinecraftSessionService.getTextures` 的 `requireSecure=false`）
  4. MotionBlur 钩子（`Minecraft.runGameLoop` 的 `isNvidia → applyMotionBlur`）
  5. 退出调用 `Augustus.stop()`（`shutdownMinecraftApplet`）
