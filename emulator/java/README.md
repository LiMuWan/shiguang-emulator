# K21 的 Java ME 引擎

在 Windows x64 上，把来源可信、自己有权使用的旧手机游戏 `.jar` 加到游戏库，再从模拟器里打开。常见的 MIDP 2.0 画布游戏可先试 240 × 320，画面裁切时换 176 × 220。程序按所选屏幕的实际尺寸启动，切换机型请先退出游戏。

## 先试内置游戏

**九宫灯**共八关。按数字 1 到 9，所选格和上下左右相邻格一起反转。也可用方向键选择，再按确认，或者点画面。全亮后按确认进入下一关。按井号或左软键重置本关，星号或右软键退出。首关依次按 1、5、8 可以三步完成。退出重开后，关卡和成绩应当保留。

**按键实验室**显示原始键值和按下、松开、连发计数。按住上、右和 5，三个格子应一起亮起。松开后恢复。星号和井号一起按可退出。

| 手机按键 | 送给全屏 Canvas 的值 |
|---|---|
| 上、下、左、右、确认 | −1、−2、−3、−4、−5 |
| 左软、右软 | −6、−7 |
| 接听、挂机 | −10、−11，前端保留的系统按键可能不会转发 |
| 数字 0 到 9、星号、井号 | 48 到 57、42、35 |

有系统菜单的 LCDUI 界面优先执行对应软键命令。方向键和确认可通过 `GameCanvas.getKeyStates()` 轮询。按住按键约 360 毫秒后开始连发，目标间隔约 85 毫秒。画面输出只保留最新一帧，编码上限每秒 50 帧。游戏自身帧率、电脑负载和浏览器刷新都会影响体验。

## 运行和安装

发行版保留启动器旁的 `java/K21Host.jar`、`java/runtime.policy`、`java/demo/` 和 `java/licenses/`。第一次准备引擎时，先查找 `java/archives/` 内的原包，按 `setup.py` 里的长度和 SHA-256 校验。缺少必需包时才会尝试联网下载。准备完成后无需再联网，也无需更改系统 Java 或 PATH。

| 文件 | 用途 |
|---|---|
| `OpenJDK17U-jre_x64_windows_hotspot_17.0.21.1_2.zip` | 必需，Windows x64 的固定版本 JRE |
| `microemulator-2.0.4.jar` | 必需，Java ME 兼容库 |
| `microemu-nokiaui-2.0.4.jar` | 可选，扩展部分诺基亚接口。放进 `java/archives/` 后自动识别 |
| `M3G.jar` | 发行版附带的可选 3D 扩展，放在 `java/` 下。与宿主分开加载，不需要额外的原生图形库 |

默认安装位置为 `%LOCALAPPDATA%\K21\Java\17.0.21.1-2`。也可在程序的 `java/runtime/` 内并排放置解压后的 `jdk-17.0.21.1+2-jre/` 与原版 MicroEmulator JAR。网络版准备器不经过游戏提供的下载链接。删除 Java 缓存前先关闭模拟器，游戏存档在各自的存档目录内，独立于运行库。

## 兼容范围

部分早期 MIDlet 在打开标题画面之前就会加载无线消息接口。宿主提供 `javax.wireless.messaging` 的五个接口声明，供这些程序加载。没有实现短信收发、订购或付费服务。必须依赖这些服务的功能仍可能无法使用。

**3D 游戏**使用独立的 FreeJ2ME+ 软件渲染扩展，支持部分 JSR-184 接口。已在 240 × 320 下用《Fight it out》0.4 试过 3D 场景、数字键移动和菜单。用 2、4、6、8 移动，1、3、7、9 斜走，5 执行当前动作，星号切换菜单。菜单里按 2、8 选择，5 确认，0 返回。没有通关测试。作者的发行说明提到第五层下楼时可能遇到内存问题。

扩展只读游戏包内的资源，渲染到屏幕时复用像素缓冲区。游戏绘制的 2D 背景和透明图层混合、部分模型格式及仅靠系统属性判断 3D 支持的程序，可能出现兼容问题。关闭游戏后将 `java/M3G.jar` 移到目录外即可停用扩展，普通 2D 游戏仍能运行。

- 使用清单中的首个 `MIDlet-1` 入口。需要 `MIDlet-Name`、`MIDlet-Vendor` 和 `MIDlet-Version`。不执行桌面 `Main-Class`。入口类字节码版本最高为 52，旧版字节码工具仍可能不支持部分指令。
- Java 接口在游戏旁发现同名 `.jad` 时，只补充清单未提供的自定义属性，忽略远程地址和替换入口的字段。前端若只导入 JAR，依赖额外 JAD 参数的游戏可能无法运行。
- 已验证自编 MIDlet 的全屏绘制、触控、组合按键、RMS、JAR 资源加载和 GameCanvas 状态轮询。选配 Nokia UI 后也验证过 `FullCanvas`。不同机型皮肤共用同一套键值。厂商私有扩展、3D、音频、短信、浏览器调用、联网登录、依赖计费服务的游戏均不保证可用。示例游戏没有音频。
- RMS 位于宿主传入的存档目录下的 `<JAR 的 SHA-256>/.microemulator/suite/`。更换包内容会得到另一份存档。正常退出会请求 MIDlet 保存和销毁。强制结束可能丢失最后一次未落盘的操作。

## 隔离和限制

只打开自己信任的本地程序。该模块在独立 Java 17 进程中运行旧字节码。使用严格加载器、独立策略、专用临时目录和按游戏隔离的 RMS。游戏不获任意文件、套接字、启动进程的权限。内置测试只验证列出的权限，不构成对恶意程序的安全保证。请保持引擎、运行库和存档目录可信。旧版 Security Manager 已弃用，禁止通过去掉启动参数来兼容新版 Java。参见 [Oracle 的迁移说明](https://docs.oracle.com/en/java/javase/27/security/security-manager-is-permanently-disabled.html)。

- 单包上限 32 MiB，清单和 JAD 分别最多 64 KiB，最多 12,000 项，声明的解压总量最多 96 MiB。拒绝外部 Class-Path、目录越界、加密包及重复条目。
- Windows Job Object 在放行游戏前绑定 JVM，限制单进程和 384 MiB 提交内存，主程序退出时回收子进程。JVM 堆最多 96 MiB。参见 [Microsoft 的 Job Object 限制说明](https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-jobobject_basic_limit_information)。
- 首帧超时为 12 秒，输入排队上限 128 项。每 5 秒检查一次 RMS 目录，超过 16 MiB 或 1,024 项时结束游戏。检查间隔内仍可能暂时超限。运行期间没有硬性 CPU 时限，若游戏卡住请从模拟器退出该游戏。

## 开发与复测

在含源码的 `emulator/java/` 目录中，用 64 位 Python 3 执行。只用 Python 标准库。`build.py` 和 `--probe` 另需 PATH 中有 JDK 17 或更新版本。发行版运行已编译的 JAR，无需编译器。

```powershell
python -B setup.py
python -B setup.py --check
python -B verify.py
```

若没有离线扩展包，可选执行 `python -B setup.py --nokia`。从源码构建并做权限与画面测试可运行以下两条命令。

```powershell
python -B build.py
python -B verify.py --probe
```

`verify.py` 在临时目录中实测九宫灯过关、点按、重置、退出、RMS 读写和存档隔离，对按键实验室测试 128 × 160、176 × 220、320 × 240、480 × 640。`--probe` 另外查询五种权限是否被拒绝，检查 JAD 自有参数、JAR 内资源和 GameCanvas 轮询。探针只做权限查询，不访问网络或任意文件。选配扩展后会一并实例化 Nokia FullCanvas，测试 M3G 的贴图读取、绘图平移与裁剪。单独重建 3D 扩展可用 `python -B build.py --m3g`。

`java.setup.install()` 是阻塞、无控制台的准备入口。`java.runner.ready()` 只检查本机。创建 `JavaSession(jar, data_dir, width, height)` 后，在宿主线程传入 `key(code, down)` 和 `touch(x, y, down)`。`frame()` 返回最近一张 PNG，尚未准备好时返回空字节。`error` 非空时停止轮询，结束时务必调用 `close()`。PyInstaller 冻结版从 EXE 旁的 `java/` 读取资源，源码版从模块目录读取。

第三方软件版本、原包链接、源码和许可见 [来源及许可](licenses/NOTICE.md)。
