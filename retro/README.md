# K21 怀旧运行环境

## 从哪里开始

| 入口 | 现在能做什么 | 还缺什么 |
|---|---|---|
| 游戏 → MRP → 九宫灯 | 桌面内解释并运行原创 [NineLights.mrp](mrp/NineLights.mrp)，支持数字键或点屏 | 安卓真机延时、掉帧、来电切换测试 |
| 游戏 → MRP → 按键测试 | 运行原创 [KeyLab.mrp](mrp/KeyLab.mrp)，按住的方向、软键与数字会同时亮起，右软退出 | 真机测按键手感、扫描和系统派发 |
| 游戏 → 打开 JAR / JAD / MRP | 校验文件结构。两份已知 MRP 可直接运行。其他包经确认交给相应运行时 | Java ME 要装独立运行时，第三方 MRP 要接入授权的完整运行时 |
| 游戏 → Java ME 运行库 | 调用 J2ME Loader 正式包，可用 [KeyLab.jar](midlet/KeyLab.jar) 试键 | 当前桌面 APK 未包含该第三方应用 |
| 游戏 → 冒泡社区 | 用外部浏览器打开[社区介绍](https://www.kmgame1.com/about.html) | 老客户端、登录协议、服务端存续和游戏授权需运营方逐项确认 |

**九宫灯玩法**　按 1 到 9 任一键，翻转该灯和上下左右相邻灯的明暗。全部点亮就赢。`#` 重置，`*` 或右软退出。复测时从初始状态依次按 1、5、8，应出现全部九灯点亮的提示。

以下为第三方 vmrp WebAssembly 引擎在本地实际运行两份原创 MRP 的画面。画面来自电脑版浏览器，液晶显示效果与机身延时仍需真机测量。

| 初始画面 | 通关 | 上 + 右 + 5 |
|---|---|---|
| ![初始](mrp/vmrp-NineLights-start.png) | ![全亮](mrp/vmrp-NineLights-win.png) | ![三键同按](mrp/vmrp-KeyLab-chord.png) |

## MRP 的两条执行路径

**桌面内的演示解释器**　[生成器](mrp/build.py) 直接写入 MRPG 索引、带 NUL 的 `start.mr` 名称、脚本和 CRC32。脚本采用 `1B 4D 52 50 80 01` 头及 32 位小端整数，注册 `dealevent` 接收按下与松开。游戏规则、灯的初始状态与绘制命令保存在 MRP 内。[MrpProgram](android/k21/retro/MrpProgram.java) 解释 LOADK、GETGLOBAL、SETGLOBAL、ADD、SUB、EQ、JMP、CALL、RETURN、CLOSURE，主机只提供清屏、矩形、文字、刷新和退出。

桌面进程先核对完整包 SHA-256，只运行随项目提供的两份已知字节流。每包 ≤16 KiB，每函数 ≤256 常量和 2,048 条指令，仅前跳，不支持递归。每个按键事件最多 2,048 条指令、128 次主机调用。无任意代码加载、文件、短信、网络或 ARM 扩展接口。数字和方向仅派发边沿，焦点丢失补松键。单帧 RGB565 约 150 KiB，240×320 在 480×640 有效绘图区可整数放大 2 倍。渲染随事件刷新。此处的执行预算不能直接换算为硬件毫秒数。

**第三方 MRP**　[RetroArchive](android/k21/retro/RetroArchive.java) 支持新版索引式和旧版顺序式预检，核对包头、长度、索引边界和 `start.mr`，不解压执行用户代码。仅有 `.ext` 的插件、非标准入口和部分封装版本会被拒绝。其他通过检查的包交给独立应用，需与桌面使用同一产品应用证书、不同 UID，且声明签名级导入权限。没有适配包时会显示缺少运行时。请勿使用平台密钥签游戏应用，避免给旧游戏系统权限。

[Mrpoid 2018](https://github.com/Yichou/mrpoid2018/tree/46694aefcdacd42ab8fdb2b6209c588a01b60dd2) 的 [构建文件](https://github.com/Yichou/mrpoid2018/blob/46694aefcdacd42ab8fdb2b6209c588a01b60dd2/lib/build.gradle) 只列 x86 和 armeabi-v7a。若采用这条路线，需要 ARMv7 用户空间、可用的 32 位进程和兼容的原生库。拿到板卡后读取 `adb shell getprop ro.product.cpu.abilist32`，再用真实 APK 和已授权样本验证。仅凭 SoC 写着 64 位无法作出结论。另一个方向是 [vmrp](https://github.com/vmrp/vmrp/tree/ffe01e9fc203a830ad55b6b9636500e0fdc971b4) 的 ARM 指令模拟，能绕开宿主进程位数绑定，但需单独验证速度、音频、存储、插件和许可。

### 完整运行时移植接点

1. 仅在有完整授权并完成现代 Android 适配的独立运行时工程中，加入 [K21OpenActivity](port/com/mrpoid/app/K21OpenActivity.java)、[K21Input](port/com/mrpoid/app/K21Input.java) 和 [Manifest 片段](port/AndroidManifest.fragment.xml)。同时复用 `RetroArchive.java`、`MrpKeys.java`、`MrpAndroidKeys.java`。保持应用 ID `com.mrpoid.mrpliset`。桌面配置已包含该包的可见性与签名权限申请。
2. 原 [ExternActivity](https://github.com/Yichou/mrpoid2018/blob/46694aefcdacd42ab8fdb2b6209c588a01b60dd2/lib/src/main/java/com/mrpoid/app/ExternActivity.java) 把 URI 的 path 当作文件系统路径。请关闭其对外导出。新接收端仅接受 `ACTION_VIEW + application/mrp + content://` 和临时读权限，经流复制并复检后，以 SHA-256 文件名在应用私有目录落盘。单包 ≤16 MiB，导入包总额 ≤64 MiB。清理旧导入包需单独做用户可控的删除界面。
3. 所有虚拟机进程初始化时必须让 `Emulator.getVmFullPath()` 指向 `getFilesDir()` 下相同的子目录，如 `files/vm/mythroad/240x320/`。先创建目录并按授权部署字体，用应用私有路径替换原始公共 SD 卡根。接收端会拒绝公共路径。使用相对名交给 `MrpoidMain.runMrp`。需改造旧版服务启动和生命周期管理。
4. 在游戏画面有焦点时使用 `K21Input.dispatch(event)`，消费已识别的事件。禁用旧画面对同一物理键的重复派发。弹出编辑框、来电和暂停前调用 `releaseAll()`。上游 [EmuScreen.handleKeyEvent](https://github.com/Yichou/mrpoid2018/blob/46694aefcdacd42ab8fdb2b6209c588a01b60dd2/lib/src/main/java/com/mrpoid/core/EmuScreen.java) 需尤其检查松键路径。
5. 上游 [库清单](https://github.com/Yichou/mrpoid2018/blob/46694aefcdacd42ab8fdb2b6209c588a01b60dd2/lib/src/main/AndroidManifest.xml) 含拨号、短信、电话状态和网络等权限。离线版应移除对应权限与宿主接口，检查合并后的清单，测试系统拒绝时的行为。清除非必要统计和自动下载，完全隔离付费与联网。用独立 UID、无特权、无共享存储的进程验证旧软件。对运行 ARM 插件的 VM 还需逐项审查宿主接口与文件边界。
6. 验收门槛包括 Android 13/14 上冷启动、切后台、来电、锁屏、中文字体与音频、存档、按住并松开三键，以及单个游戏异常后桌面可恢复。接收端只通过针对上游 API 签名桩的编译检查，未与完整旧工程链接、安装或上机。

Mrpoid 部分文件有 Apache-2.0 头，尚未确认仓库中全部原生库、字体和插件授权。vmrp 仓库附 [GPL-3.0](https://github.com/vmrp/vmrp/blob/ffe01e9fc203a830ad55b6b9636500e0fdc971b4/LICENSE)，打包前另核对随附运行时、字体和游戏的分发条件。本项目未附这些第三方二进制。

## Java ME

1. 选用 [J2ME Loader 1.9.1 正式发布版](https://github.com/nikita36078/J2ME-Loader/releases/tag/1.9.1)。在电脑上执行 `python verify_loader.py <下载的APK路径>` 可离线核对本次检查的 GitHub 版哈希和 ARM ABI。该程序不安装 APK。上游主项目附 [Apache-2.0 许可](https://github.com/nikita36078/J2ME-Loader/blob/4c6da8438d9226973820b3de902f35efc225d952/LICENSE)，产品预装前复核所有第三方依赖。
2. 已用 aapt2、apksigner 核验正式 1.9.1-open、版本号 103，包名 `ru.playsoftware.j2meloader`，包含 arm64-v8a、armeabi-v7a、x86、x86_64。该 APK 的签名证书 SHA-256 为 `de1bd54dfc5a8b856c4e82486dfb0c9857427b8f918f2a35d029d5bf569af79c`。桌面按包名寻址，安装来源仍需核验。调试版的 .debug 后缀不匹配。
3. 在 J2ME Loader 中开启 **Keypad phone mode**，关闭虚拟键盘、平滑缩放和不需要的过滤，先用 240×320、竖屏、等比居中测试。176×220 原画按两倍显示为 352×440。若游戏涉及 Motorola、Sony Ericsson、诺基亚扩展键或触摸 API，逐包存配置。
4. 将 `midlet/KeyLab.jar` 复制到设备的下载目录，桌面选择「游戏 → 打开 JAR / JAD / MRP」。确认文件名称和来源后交给 J2ME Loader，在其安装器中完成转换并启动。按住「上 + 右 + 5」，松开方向再松开 5，观察 D / U / R（按下、松开、重复）计数。`* + #` 同按可退出。测试包使用 Java 8 类文件和 MIDP 2.0 API，未做老式 CLDC 物理机预校验。
5. 打开 `.jad` 时仅支持简单、单行字段的本地描述文件，JAR 地址须为同目录 ASCII 文件名。系统选择器不会自动授予旁边文件权限，运行时可能再次询问 JAR 路径。远程 JAD 和跨目录 URL 在本桌面被拒绝。普通 JAR 可以直接导入。

![在 MicroEmulator 中运行 KeyLab](midlet/KeyLab.png)

桌面采用 [Android 系统文档选择器](https://developer.android.com/reference/android/content/Intent#ACTION_OPEN_DOCUMENT) 和[临时读取授权](https://developer.android.com/training/secure-file-sharing/share-file)。校验在单个后台任务执行，限制原文件 16 MiB、JAR 顺序展开 32 MiB、条目 4,096、清单 64 KiB。仅核对元数据和结构，未验证所有资源与运行代码，外部运行时仍须按不可信数据处理，尤其是可能变化的 URI。JAR 与 JAD 的目标行为见上游 [Manifest](https://github.com/nikita36078/J2ME-Loader/blob/4c6da8438d9226973820b3de902f35efc225d952/app/src/main/AndroidManifest.xml) 和 [AppInstaller](https://github.com/nikita36078/J2ME-Loader/blob/4c6da8438d9226973820b3de902f35efc225d952/app/src/main/java/ru/woesss/j2me/installer/AppInstaller.java)。

## 键位契约

| K21 | Android 键码名 | Java ME 默认布局 | MRP |
|---|---|---|---|
| 0–9 | 0–9 | 48–57 | 0–9 |
| 星、井 | STAR、POUND | 42、35 | 10、11 |
| 上、下、左、右 | DPAD_UP、DOWN、LEFT、RIGHT | −1、−2、−3、−4 | 12、13、14、15 |
| 确认 | DPAD_CENTER | −5 | 20 |
| 左软、返回 | SOFT_LEFT、BACK | −6、−7 | 17、18 |
| 接听、结束 | CALL、ENDCALL | 系统优先 | 系统优先 |

[MicroActivity](https://github.com/nikita36078/J2ME-Loader/blob/4c6da8438d9226973820b3de902f35efc225d952/app/src/main/java/javax/microedition/shell/MicroActivity.java) 在按键手机模式下将 BACK 转为 SOFT_RIGHT，[KeyMapper](https://github.com/nikita36078/J2ME-Loader/blob/4c6da8438d9226973820b3de902f35efc225d952/app/src/main/java/javax/microedition/lcdui/keyboard/KeyMapper.java) 补齐方向中心键。若关掉该模式，BACK 默认打开选项菜单。MRP 编码参照 [MrDefines](https://github.com/Yichou/mrpoid2018/blob/46694aefcdacd42ab8fdb2b6209c588a01b60dd2/lib/src/main/java/com/mrpoid/core/MrDefines.java)。

## 冒泡社区的边界

[杭州凯米的社区介绍](https://www.kmgame1.com/about.html) 展示了 MRP、社区应用及小程序入口。旧客户端的账号、登录、聊天、服务器列表和联机游戏依赖对应运营系统。项目只提供外部浏览器入口，不携带客户端、账号或支付模块。下一步通过[运营方客服](https://www.kmgame1.com/custom.html) 核实目标游戏版本、服务地区、测试账号、支持协议和授权范围，再分别验证。未确认前保留离线模式。

## 本地复测

以下命令从 `retro` 目录运行。使用 Python 3 和含 java、javac 的 JDK 11 以上版本。桌面 APK 使用父目录 `android/build.py` 编译。

```powershell
python mrp/build.py
python test.py
python test.py --apk ../android/out/K21-debug.apk
```

生成器会覆盖两份自制 MRP，测试会刷新两张 JVM 渲染图片。已通过 29 项归档检查和 107 项解释器、键状态检查，覆盖超限与截断、错误入口、重复边沿、失焦清键、九宫灯复位与解法。测试不要求联网。最后一行须在 APK 生成后运行，用来核对两份内置 MRP 及 DEX 中的白名单哈希。若主动修改字节码，须复核变化再更新 `MrpProgram` 的两条白名单哈希。

**可选交叉检查**　把 [MicroEmulator 2.0.4](https://central.sonatype.com/artifact/org.microemu/microemulator/2.0.4) 放在工程外的本地目录。`python midlet/build.py <microemulator-2.0.4.jar>` 构建测试 MIDlet。`python midlet/check.py <microemulator-2.0.4.jar>` 在真实 LCDUI 桌面模拟器中以 240×320 加载 JAD 与 JAR，验证按下三键、重复一次、释放三键，保存 `midlet/KeyLab.png`。已实跑通过。

**MRP 交叉检查**　使用[上游 vmrp Web 版](https://vmrp.github.io/vmrp_v1.0/main.html) 的 `vmrp.js`、`vmrp.wasm`，另备上述固定提交的 `wasm/dist` 目录。运行 `python tests/vmrp_check.py <wasm/dist路径> <引擎目录>`。需 Python Playwright、Pillow、本机 Chrome。脚本核验引擎哈希，在独立浏览器中拦截所有页面请求，只提供本地引擎、字体、必要脚本和自制 MRP。已通过启动、九灯全亮与三键同按检查。用于核查格式的上游代码见 [索引和绘图接口](https://github.com/vmrp/vmrp/blob/ffe01e9fc203a830ad55b6b9636500e0fdc971b4/mythroad/mythroad.c)、[字节码结构](https://github.com/vmrp/vmrp/blob/ffe01e9fc203a830ad55b6b9636500e0fdc971b4/mythroad/src/mr_undump.c) 和 [操作码](https://github.com/vmrp/vmrp/blob/ffe01e9fc203a830ad55b6b9636500e0fdc971b4/mythroad/src/h/mr_opcodes.h)。

**仍需实测**　Android 真机分屏/锁屏恢复、三键松开、长按重复、屏幕录制对比帧时间、J2ME Loader 实机导入、完整 MRP 宿主与冒泡联网。当前所有截图来自桌面端软件环境。
