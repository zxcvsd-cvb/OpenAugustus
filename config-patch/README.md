# 配置系统修复说明 (config-patch)

针对 OpenAugustus b4.23.3 在 FCL / Android 环境下配置系统的三个缺陷。

---

## 问题 1：加载别人的配置后，视觉类功能参数不加载 / 不保存

### 现象

- 加载配置后，ESP / HUD / ArrayList 等视觉模块的部分参数不生效
- 改完参数点 Save，退出再进又恢复原样

### 根因

`Module` 构造器里有两个默认值为 `true` 的开关：

```java
// Module.<init>
new BooleanProperty(this, "M_C", Boolean.valueOf(true))   // 配置键 M_C
new BooleanValue("LoadFromConfig", true)                   // GUI 里显示为 LoadFromConfig
```

`isLoadFromConfig()` 实际读取的是 `mC`：

```java
public boolean isLoadFromConfig() {
    return this.mC.getValue();     // 即配置里的 "M_C"
}
```

而 `ModuleSettingsConfigSection.isAllowedInReadOnlyConfig()` 用它做过滤：

```java
private static Boolean isAllowedInReadOnlyConfig(ConfigProperty p) {
    if (p instanceof Module) return true;
    if (p instanceof Setting) {
        Setting s = (Setting) p;
        Module parent = s.getParentModule();
        if (parent != null && !parent.isLoadFromConfig()) return true;   // ← 关键
        if (s.isVisualOnly()) return true;
        return s instanceof DoubleValue;
    }
    ...
}
```

**结论**：`M_C = true` 的模块，其所有 Setting 在保存时被过滤掉，只剩
`isVisualOnly()` 的项和 `DoubleValue` 类型的项。

实测原配置 **168 / 255 个模块 `M_C = true`**，包括：

| 模块 | 修复前 M_C |
|---|---|
| HUD | true |
| ArrayList | true |
| KillAura | true |
| Speed / Fly / Scaffold | true |

### 修复

**A. 配置侧**（无需重新打包即可生效）

把 `augustus/settings/Modules_Settings.json` 里全部模块的 `M_C` 设为 `false`：

```python
import json
d = json.load(open(P, encoding='utf-8'))
for k, v in d.items():
    if isinstance(v, dict) and v.get('M_C') is True:
        v['M_C'] = False
json.dump(d, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
```

**B. 代码侧**（ASM 补丁，见 `tools/ConfigFix.java`）

把 `isAllowedInReadOnlyConfig()` 改为恒返回 `TRUE`，彻底取消这个过滤：

```java
// 补丁后字节码
0: getstatic java/lang/Boolean.TRUE
3: areturn
```

---

## 问题 2：点 Save 无法直接保存，必须 Esc → Quit 才生效

### 现象

改完参数点 Save 没反应，必须按 Esc 再点 Quit Game，配置才真正落盘。

### 根因

`ModuleConfigStorage.saveConfig()` 把整个流程包在 `try/catch(Exception)` 里：

```java
public void saveConfig(String name, String dir, boolean editable) {
    try {
        JsonObject json = buildConfigJson(name, editable);
        writeJsonFile(new File(getDirectoryPath() + dir, name + ".json"), json);
        ClientSounds.playSound(ClientSounds.AUGUSTUS_TEXTURE2);
        notifyConfigStatus("Config saved: " + name + " (" + ms + "ms)", INFO);
    } catch (Exception e) {
        e.printStackTrace();      // ← 只打印堆栈，界面无任何提示
    }
}
```

保存失败时用户完全看不到提示，表现为“点了没反应”。

### 修复

在 catch 块开头插入醒目输出（见 `tools/ConfigFix.java` 的 `verboseSave` 模式）：

```java
System.err.print("[Augustus] Config save FAILED: ");
e.printStackTrace();
```

这样失败原因会出现在 `latest.log` 里。

---

## 问题 3：jar 内 122 个文件损坏（CRC 错误）

### 现象

偶发的 `NoClassDefFoundError` / 音效不播放 / 配置写入异常。

### 根因

历史多次补丁替换累积造成。损坏分布：

| 包路径 | 损坏数 | 影响 |
|---|---|---|
| `it/unimi/dsi/fastutil/doubles/` | 18 | DoubleValue 数值存储 |
| `it/unimi/dsi/fastutil/floats/` | 96 | 浮点集合运算 |
| `assets/augustus/sounds/` | 8 | 音效播放失败 |

`fastutil` 是 `Setting` 数值属性、`Categorys` 模块列表、
`ViaVersion` 映射表共同依赖的底层库。

### 修复

从完好副本回填，然后全量 CRC 复检：

```python
import zipfile
z = zipfile.ZipFile(JAR)
bad = [it.filename for it in z.infolist()
       if not it.filename.endswith('/') and _crc_fail(z, it.filename)]
# 从 good.jar 回填 bad 列表里的文件
```

复检结果：**44,201 条目 / 0 损坏**。

---

## 补充修复：FCL 环境系统托盘崩溃

### 现象

```
java.lang.UnsupportedOperationException
    at java.awt.TrayIcon.<init>
    at net.augustus.utils.SystemTrayNotifier.init(SystemTrayNotifier.java:25)
    at net.augustus.Augustus.initializeClient(Augustus.java:131)
```

紧接着：

```
java.lang.NullPointerException: Initializing game
    at net.minecraft.client.gui.GuiMainMenu.initGui(GuiMainMenu.java:236)
```

### 根因

`SystemTrayNotifier.init()` 是 `initializeClient()` 里的第一个调用。
FCL 无系统托盘，`new TrayIcon(...)` 抛 `HeadlessException`（继承自
`UnsupportedOperationException`）。

而该方法异常表只捕获 `IOException` 和 `AWTException`：

```
Exception table:
   from  to  target type
      0  31    34  Class java/io/IOException
     35  94    97  Class java/awt/AWTException
```

`UnsupportedOperationException` 不在其中，异常逃逸，`initializeClient()`
中断，后续 `moduleManager` 等初始化全部未执行，
于是 `GuiMainMenu.initGui` 访问 `ClientManagers.moduleManager.invisMode` 时 NPE。

### 修复

把整个 `init()` 包进 `try/catch(Throwable)`（见 `tools/PatchTrayGuard.java`）：

```
Exception table（补丁后）:
   from  to  target type
      0  31    34  Class java/io/IOException
     35  94    97  Class java/awt/AWTException
      0  99    99  Class java/lang/Throwable   ← 新增兜底
```

---

## 构建与验证

### 编译补丁工具

```bash
ASM=$FCL/.minecraft/libraries/org/ow2/asm/asm/9.9/asm-9.9.jar
ASM_TREE=$FCL/.minecraft/libraries/org/ow2/asm/asm-tree/9.9/asm-tree-9.9.jar

javac -proc:none -cp $ASM:$ASM_TREE -d out tools/ConfigFix.java
javac -proc:none -cp $ASM:$ASM_TREE -d out tools/DefaultFalse.java
javac -proc:none -cp $ASM:$ASM_TREE -d out tools/PatchTrayGuard.java
```

### 应用补丁

```bash
# 补丁1：取消只读配置过滤
java -cp $ASM:$ASM_TREE:out ConfigFix allowAll   in/ModuleSettingsConfigSection.class out/ModuleSettingsConfigSection.class

# 补丁2：保存失败可见
java -cp $ASM:$ASM_TREE:out ConfigFix verboseSave   in/ModuleConfigStorage.class out/ModuleConfigStorage.class

# 补丁3：托盘异常兜底
java -cp $ASM:$ASM_TREE:out PatchTrayGuard   in/SystemTrayNotifier.class out/SystemTrayNotifier.class
```

### 验证结果

```
jar 完整性      44,201 条目 / 0 损坏
类加载          8/8 通过 (-Xverify:all)
isAllowedInReadOnlyConfig(null) = true
配置 M_C=true   0 个（修复前 168 个）
视觉模块参数     ESP 100 / BlockESP 411 / HUD 23 / ArrayList 38  全部保留
```

---

## 已知遗留

`Module` 构造器里 `M_C` 和 `LoadFromConfig` 的默认值仍是 `true`。
新建模块时依然会带上这个默认值，需要手动在 GUI 里关掉，
或使用 `tools/DefaultFalse.java` 把默认值改为 `false`。

```bash
java -cp $ASM:$ASM_TREE:out DefaultFalse   in/Module.class out/Module.class
```

---

## 文件清单

```
config-patch/
├── README.md                          本文档
└── tools/
    ├── ConfigFix.java                 配置过滤 + 错误可见
    ├── DefaultFalse.java              M_C 默认值改 false
    └── PatchTrayGuard.java            托盘异常兜底
```
