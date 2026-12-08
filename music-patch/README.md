# DangoMusic 音乐插件修复

本目录包含把 **DangoMusic** 音乐插件接入 OpenAugustus（Minecraft 1.8.9）时所做的全部修复。

> 插件本体不在本仓库（它是第三方 Kotlin 项目），这里只放**接入层与补丁**。

---

## 一、问题清单

| # | 现象 | 根因 | 状态 |
|---|---|---|---|
| 1 | 音乐模块完全没出现 | `ModuleManager` 未创建插件实例 | ✅ 已修 |
| 2 | 播放无声，报 `NoSuchMethodError` | LWJGL 2/3 的 `alcGetCurrentContext` 签名不匹配 | ✅ 已修 |
| 3 | 二维码显示不出来 | 缺 zxing 库 | ✅ 已修 |
| 4 | 3D 歌词/灵动岛不显示 | `FontRenderer.getCharWidth` 是 private | ✅ 已修 |
| 5 | 登录后仍无法播放 | 未登录时 `playerUrl` 返回空，无外链兜底 | ⚠️ 需登录 |

---

## 二、逐项详解

### 问题 1：模块没被创建

**现象**：游戏里找不到 `DangoMusic` 模块。

**根因**：`AugustusModule` 需要被实例化才会注册进 `ModuleRegistry`。
`Module` 的构造器内部会执行：

```java
Augustus.getInstance().getModuleRegistry().getModules().add(this);
registerInCategory();
```

所以只要 `new AugustusModule()` 就能自动注册，关键是**在哪里 new**。

**修复**：在 `Augustus.initializeClient()` 中 `moduleManager` 赋值**之后**创建。

```
118: putfield moduleManager          ← 字段已赋值
121: aload_0
122: new AugustusModule              ← 现在创建，getModuleManager() 不为 null
129: putfield dangoMusic
```

> ⚠️ **不能**放在 `ModuleManager.<init>` 的 `return` 之前。
> 因为 `AugustusModule` 构造时会调 `setToggled(true)` → `toggle()` →
> `Augustus.getInstance().getModuleManager().sortModules()`，
> 而此时 `moduleManager` 字段还是 `null`，直接 NPE 崩溃。

对应工具：`tools/DangoInject2.java`

---

### 问题 2：音频无声（核心）

**现象**
```
NoSuchMethodError: org.lwjgl.openal.ALC10.alcGetCurrentContext()Lorg/lwjgl/openal/ALCcontext;
OpenAL output unavailable: ...
Default audio line failed: IllegalArgumentException: No line matching interface SourceDataLine
Music decode failed
```

**根因（关键）**

FCL / Krypton 环境实际运行的是 **LWJGL 3.3.6**，日志可证：
```
[Client thread/INFO]: LWJGL Version: 3.3.6-snapshot
[OptiFine] LWJGL: 3.3.6-snapshot
MainClass: mio.Wrapper
```

它通过 **LWJGLX 兼容层**提供 `org.lwjgl.openal.*` 这些 LWJGL2 风格的类名，但：

| 实现 | `alcGetCurrentContext()` 返回 |
|---|---|
| LWJGL 2 官方 | `ALCcontext`（对象）|
| LWJGL 3 原生 | `long` |
| LWJGLX 兼容层 | 视版本而定 |

插件按 LWJGL2 签名编译，运行期一旦签名对不上就 `NoSuchMethodError`。

同时 **Java Sound 也不可用**：FCL 的 proot 环境没有 ALSA/PulseAudio，
`AudioSystem.getMixerInfo()` 返回空数组，任何格式都 `supported=false`。

所以**唯一可行路径**是用游戏自己的 OpenAL。

**修复**：改用**反射**读取 context，运行时自动适配：

```java
Class<?> alc10 = Class.forName("org.lwjgl.openal.ALC10");
Method m = alc10.getMethod("alcGetCurrentContext");
Object v = m.invoke(null);
if (v instanceof Long) {
    return (((Long) v) == 0L) ? null : v;   // LWJGL3 原生：0 = 无环境
}
return v;                                    // LWJGL2 / LWJGLX：ALCcontext 对象
```

**同时必须遵守一条铁律**：

> **绝不调用 `alcMakeContextCurrent` 切换环境。**

只读取游戏已有的 context，建自己的音源和缓冲。否则会抢走游戏的声音通道，
所有音效变成杂音。

```java
// OpenAlAudioOutput 构造：只读不写
public OpenAlAudioOutput(int sampleRate, int channels) {
    this.context = currentContext();        // 只读
    if (this.context == null) throw new IllegalStateException("no OpenAL context");
    this.source = AL10.alGenSources();      // 建自己的音源
    AL10.alSourcei(source, AL10.AL_SOURCE_RELATIVE, AL10.AL_TRUE);
    AL10.alSource3f(source, AL10.AL_POSITION, 0f, 0f, 0f);
    AL10.alSourcef(source, AL10.AL_ROLLOFF_FACTOR, 0f);
}
```

对应源码：
- `src/me/sorihiko/dango/augustus/OpenAlContext.java`
- `src/me/sorihiko/dango/augustus/OpenAlAudioOutput.java`

**实现要点**

| 项 | 值 |
|---|---|
| 缓冲块数 | 5 |
| 每块时长 | ~50ms（`sampleRate / 20`）|
| 总延迟 | ~250ms |
| 格式 | `AL_FORMAT_STEREO16` / `AL_FORMAT_MONO16` |
| 音量 | `alSourcef(AL_GAIN)` |
| 丢帧检测 | `getLost()` 比对 context 对象 |

---

### 问题 3：二维码显示不出来

**根因**：`NeteaseLogin.makeQr()` 依赖 zxing：

```
com.google.zxing.BarcodeFormat
com.google.zxing.EncodeHintType
com.google.zxing.common.BitMatrix
com.google.zxing.qrcode.QRCodeWriter
```

打包时如果漏了 `com/google/zxing/`（268 个类），点击 `Log in` 会抛
`NoClassDefFoundError`，界面永远停在 "Getting QR code..."。

**修复**：把完整 zxing 打进 jar。

验证方式：
```java
QRCodeWriter w = new QRCodeWriter();
BitMatrix m = w.encode(content, BarcodeFormat.QR_CODE, 240, 240, hints);
// 期望：240x240，黑像素占比 30%~50%
```

---

### 问题 4：3D 歌词 / 灵动岛不显示

**现象**
```
Dango Music world render failed: java.lang.RuntimeException:
java.lang.IllegalAccessError:
tried to access method net.minecraft.client.gui.FontRenderer.getCharWidth(C)I
from class me.sorihiko.dango.legacy.LegacyText
```

**根因**

`LegacyText.pixelCharWidth(char)` 直接调用了 `FontRenderer.getCharWidth(char)`：

```java
public float pixelCharWidth(char c) {
    return mc.fontRendererObj.getCharWidth(c);   // ← 有的版本是 private
}
```

而某些 OpenAugustus 构建里该方法是 `private int getCharWidth(char)`。
编译期用的是 MCP 映射（标为 public），运行期实际访问标志是 private → `IllegalAccessError`。

**修复**：ASM 替换调用点 + 反射绕过访问检查。

改前：
```
invokevirtual FontRenderer.getCharWidth(C)I
```

改后：
```
invokestatic LegacyTextPatch.charWidth(LFontRenderer;C)I
```

```java
public static int charWidth(FontRenderer fr, char c) {
    Method m = FontRenderer.class.getDeclaredMethod("getCharWidth", char.class);
    m.setAccessible(true);
    return (Integer) m.invoke(fr, c);
    // 兜底：拿不到就用 public 的 getStringWidth
}
```

> ⚠️ **返回类型必须是 `int`**，不能写成 `float`。
> 原指令后面紧跟 `i2f`，若改成 `float` 会造成栈类型不匹配，触发 `VerifyError`。

对应源码：`src/me/sorihiko/dango/legacy/LegacyTextPatch.java`
对应工具：`tools/PatchLegacyText.java`

**另外**：这两个功能在 `AugustusModule` 里**默认关闭**：

```java
enabled     = new BooleanValue(this, "Enabled",     true)   // 默认开
hudOverlay  = new BooleanValue(this, "HudOverlay",  false)  // 默认关 ← 灵动岛
worldLyrics = new BooleanValue(this, "WorldLyrics", false)  // 默认关 ← 3D歌词
```

必须在 ClickGui 里手动开启：
```
ClickGui → RENDER → DangoMusic
  ├─ Enabled      ✅
  ├─ HudOverlay   ← 灵动岛
  └─ WorldLyrics  ← 3D 世界歌词
```

配置位置：`.minecraft/versions/<版本名>/Augustus/settings/Modules_Settings.json`

---

### 问题 5：登录后仍无法播放

**根因**

`NeteaseApi.songUrl()` 优先请求：
```
https://interface.music.163.com/eapi/song/enhance/player/url/v1
```

**未登录时该接口返回 HTTP 200 但 body 为空**（实测确认）。
插件解析失败 → 抛异常 → `load()` 的 catch 显示兜底文案：
```
Playback request failed. Check your connection or log in again.
```

**现状**：必须扫码登录。登录后接口返回真实地址，可播完整音质。

**音源对比**

| 音源 | 游客 | 说明 |
|---|---|---|
| 网易云 | 部分可用 | 外链 `song/media/outer/url` 游客可播 128k，登录后完整 |
| QQ 音乐 | ❌ | 必须登录 |
| 酷狗 | ❌ | 必须登录 |

会员歌（`fee=8`）即使登录也只能试听 30 秒，这是网易云版权限制。

---

## 三、编译与部署

### 环境

```
JDK 8
LWJGL 2.9.4（编译期用，运行时兼容 LWJGL3）
OpenAugustus jar（提供 net.augustus / net.minecraft / kotlin）
```

### 编译

```bash
JAVAC=/path/to/jdk8/bin/javac
FIN=OpenAugustus-b4.23.3.jar
L2=lwjgl-2.9.4-nightly-20150209.jar

$JAVAC -proc:none -source 8 -target 8 -nowarn \
  -cp "$FIN:$L2" -d classes \
  src/me/sorihiko/dango/augustus/OpenAlContext.java \
  src/me/sorihiko/dango/augustus/OpenAlAudioOutput.java \
  src/me/sorihiko/dango/legacy/LegacyTextPatch.java
```

### 应用补丁

```bash
# 1) 注入 AugustusModule（改 Augustus.class）
java -cp asm-9.9.jar:asm-tree-9.9.jar:tools DangoInject2 \
  Augustus.class Augustus_new.class

# 2) 修 LegacyText（仅当 getCharWidth 为 private 时需要）
java -cp asm-9.9.jar:asm-tree-9.9.jar:tools PatchLegacyText \
  LegacyText.class LegacyText_new.class

# 3) 替换进 jar
zip -j OpenAugustus-b4.23.3.jar classes/me/sorihiko/dango/augustus/OpenAl*.class
zip -d OpenAugustus-b4.23.3.jar 'me/sorihiko/dango/augustus/OpenAlAudioOutput$Companion.class'
```

### 验证

```bash
java -Xverify:all -cp "$FIN:$L2:." YourTestClass
```

检查项：
- 22 个音乐相关类能否加载
- `OpenAlAudioOutput` 构造函数是 public `(int,int)`
- 二维码生成 240x240、黑像素 30%~50%
- 字节码里**没有**硬绑定的 `invokestatic alcGetCurrentContext`

---

## 四、日志关键行速查

| 日志 | 含义 |
|---|---|
| `Listener registered successfully -> ...MusicModule` | 插件模块注册成功 |
| `Shader linked: ...` | shader 编译链接成功 |
| `NetEase playback result=full format=mp3` | 拿到完整 MP3 |
| `Dango Music: playing through game OpenAL` | **音频输出成功** |
| `OpenAL output unavailable: ...` | 音频输出失败（看异常类型）|
| `Dango Music world render failed: ...` | 渲染失败（看异常类型）|
| `Default audio line failed: ...` | Java Sound 不可用（正常，应走 OpenAL）|

---

## 五、无关报错（可忽略）

| 报错 | 说明 |
|---|---|
| `[Augustus] GLSL unsupported ... version 460` | Augustus 自己的背景 shader，与音乐插件无关 |
| `FontFormatException: Unsupported sfnt` | `Augustus/fonts/` 下某字体格式不标准，代码已捕获 |
| `NoClassDefFoundError: com.sun.jna.Native` | FCL proot 环境 JNA 不可用，oshi 读 CPU 信息失败，无影响 |
| `Cover ... failed: unreadable image` | 封面图解码失败，不影响播放 |

---

## 六、目录说明

```
music-patch/
├── README.md                                   本文件
├── src/
│   └── me/sorihiko/dango/
│       ├── augustus/
│       │   ├── OpenAlContext.java              环境探测（反射版）
│       │   └── OpenAlAudioOutput.java          音频输出（反射版）
│       └── legacy/
│           └── LegacyTextPatch.java            getCharWidth 访问绕过
└── tools/
    ├── DangoInject2.java                       注入 AugustusModule
    └── PatchLegacyText.java                    替换 getCharWidth 调用
```
