# 第三方软件与源代码

K21 的宿主通过单独的 JVM 加载未修改的 MicroEmulator 库。`K21Host.jar` 与 `NineLights.jar` 都是本项目自编程序。第三方组件保留上游署名、版权及各自许可。这里的源码 ZIP 与相应 Maven 源码 JAR 内容逐字节相同，只改了文件后缀，避免误当游戏打开。

## Eclipse Temurin 17.0.21.1+2

[Windows x64 JRE 原包](https://github.com/adoptium/temurin17-binaries/releases/download/jdk-17.0.21.1%2B2/OpenJDK17U-jre_x64_windows_hotspot_17.0.21.1_2.zip) 来自 [Eclipse Adoptium 发布页](https://github.com/adoptium/temurin17-binaries/releases/tag/jdk-17.0.21.1%2B2)。上游说明为 GPL v2 with Classpath Exception，JRE 所含第三方许可见原包解压后的 `legal/`，包括 `java.base/LICENSE`、`ADDITIONAL_LICENSE_INFO` 和 `ASSEMBLY_EXCEPTION`。请随原包保留这些文件。参见 [Adoptium 许可说明](https://adoptium.net/docs/faq/)。

- [对应版本源码包](https://github.com/adoptium/temurin17-binaries/releases/download/jdk-17.0.21.1%2B2/OpenJDK17U-jdk-sources_17.0.21.1_2.tar.gz) 的上游 SHA-256 为 `8f1f079f28e006318c4f79f0736dbc1300cb4a07f8b7e3ff4d8efc3ef914ea73`。
- JRE ZIP 的 SHA-256 为 `739d8f2fd286dc2736d55cc8c9260980baefd275ad48cda242335bb0f08e0795`。

## MicroEmulator 2.0.4 与 Nokia UI 扩展

[父项目 POM](https://repo.maven.apache.org/maven2/org/microemu/microemu/2.0.4/microemu-2.0.4.pom) 标注 LGPL。源码头中有仅用 LGPL 2.1 或更新版的文件，也有可在 LGPL 2.1 或更新版和 Apache License 2.0 之间选择的文件。上游具体作者和版权声明保留在源码中。本目录含 [LGPL 2.1](LGPL-2.1.txt)、[Apache License 2.0](Apache-2.0.txt) 和 [项目 POM](microemu-2.0.4.pom)。

| 组件 | 原始运行库 | 对应上游源码 | 本地源码 |
|---|---|---|---|
| MicroEmulator | [2.0.4 JAR](https://repo.maven.apache.org/maven2/org/microemu/microemulator/2.0.4/microemulator-2.0.4.jar) | [Maven 源码](https://repo.maven.apache.org/maven2/org/microemu/microemulator/2.0.4/microemulator-2.0.4-sources.jar) | [ZIP](microemulator-2.0.4-sources.zip) |
| Nokia UI，可选 | [2.0.4 JAR](https://repo.maven.apache.org/maven2/org/microemu/microemu-nokiaui/2.0.4/microemu-nokiaui-2.0.4.jar) | [Maven 源码](https://repo.maven.apache.org/maven2/org/microemu/microemu-nokiaui/2.0.4/microemu-nokiaui-2.0.4-sources.jar) | [ZIP](microemu-nokiaui-2.0.4-sources.zip) |

- MicroEmulator JAR 的 SHA-256 为 `dbd5f3eb8365d3e839d6a203149e0e3776fc1a0585e16ac1fc23f76c9fcae1c6`。
- Nokia UI JAR 的 SHA-256 为 `f2ed0f8526a5788091d1fd97d4e474c2ff777a1d94fade8f8396c9e5931ea9a8`。

运行库为独立 JAR。源码版可在 `setup.py` 中更改版本、文件名、长度和校验值来链接兼容修改版，重编宿主使用 `python -B build.py`。请保持权限策略，替换后重新运行 `verify.py --probe`。本项目不限制依照相应许可证修改或为调试此类修改而进行的逆向工程。

## FreeJ2ME+ 的 JSR-184 软件渲染器

[FreeJ2ME+ 上游源码](https://github.com/TASEmulators/freej2me-plus/tree/c9bfe27959ddffad14b4385ca8d02f2b0ba41c7a/src/javax/microedition/m3g) 来自 TASEmulators 与 FreeJ2ME 贡献者。使用提交 `c9bfe27959ddffad14b4385ca8d02f2b0ba41c7a` 的 `src/javax/microedition/m3g` 共 33 个 Java 源文件，遵循 GNU GPL 第 3 版或更新版。原始文件头仍在各源码文件中。随附[上游许可全文](FreeJ2ME-Plus.txt)，另在 `M3G.jar` 的 `META-INF/LICENSE.txt` 保留相同文本。独立扩展不包含上游的桌面程序、ASM、游戏或音频。

K21 于 2026 年 12 月 29 日修改了 [Graphics3D.java](../m3g/javax/microedition/m3g/Graphics3D.java)，改为直接绘制到 MicroEmulator 的 J2SE 屏幕或可变图像缓冲区，并移除桌面线框调试模式。[Loader.java](../m3g/javax/microedition/m3g/Loader.java) 改用 `Integer.valueOf`。新增的 [Mobile.java](../m3g/org/recompile/mobile/Mobile.java) 按相同许可发布，负责在 MicroEmulator 中读取本地 MIDlet 资源、选择渲染选项和记录警告。扩展按原样提供，不附带担保。

随软件分发的 [m3g 目录](../m3g/) 包含该扩展的全部对应源码。在 Windows 的 `java/` 目录内，用 Python 3 运行 `python -B setup.py` 准备 MicroEmulator 2.0.4，在 PATH 配置 JDK 17 或更高版本后，执行 `python -B build.py --m3g` 即可从源码构建并替换独立的 `M3G.jar`。对应的[构建脚本](../build.py)、[运行库准备脚本](../setup.py)、[宿主源码](../src/K21Host.java)和[运行入口](../runner.py)均随包提供。

## MicroEmulator 包内的其他组件

- ASM 3.1，Copyright © 2000–2007 INRIA, France Telecom。见 [完整许可](ASM-3.1.txt)、[上游源码](https://repo.maven.apache.org/maven2/asm/asm/3.1/asm-3.1-sources.jar) 及 [本地源码](asm-3.1-sources.zip)。
- NanoXML 2 Lite，Copyright © 2000–2002 Marc De Scheemaecker。见 [完整许可](NanoXML-Lite.txt)，源文件在本目录 MicroEmulator 源码包的 `nanoxml/` 下。

如需再次向他人发行，须按自己实际分发的组件和方式核对对应源码的提供安排，并保留原始许可和版权声明。
