# 依赖与署名

拾光的原创代码使用 GNU GPL v3.0 only。其他项目保留各自的许可。项目与诺基亚、三星、摩托罗拉、多亲及游戏发行方没有隶属关系，产品名称和商标归各权利人所有。手机界面是为交互演示绘制的外观，不能代替特定型号的硬件和系统。

## 随 Windows 桌面版提供

| 组件 | 许可和位置 |
|---|---|
| CPython 3.12 及其随附依赖 | 打包所用解释器的许可见 Windows 目录下的 `licenses/Python.txt`，含第三方声明 |
| PyInstaller 引导程序 | GPL 及引导程序分发例外，见 `licenses/PyInstaller.txt` |
| Microsoft.Web.WebView2 1.0.2903.40 | [上游 NuGet 许可](https://www.nuget.org/packages/Microsoft.Web.WebView2/1.0.2903.40/License)，见 `desktop/LICENSE.txt` 和 `desktop/NOTICE.txt` |
| MicroEmulator 2.0.4 和 Nokia UI 扩展 | LGPL 2.1 或更新版本等，见 `java/licenses/NOTICE.md`、相应源码压缩包和 ASM、NanoXML 的许可 |
| FreeJ2ME+ 的 M3G 实现 | GPL-3.0-or-later，修改记录见 `java/licenses/NOTICE.md`，对应源码在 `java/m3g` |

从源码仓库查看时，上述路径以 [emulator](https://github.com/LiMuWan/shiguang-emulator/tree/main/emulator) 为根目录。若需要修改或重建，请在[对应的 GitHub Release](https://github.com/LiMuWan/shiguang-emulator/releases) 下载同一版本的 Source code，其中包含桌面程序、Java 宿主及 Android、MRP 示例的源代码和构建脚本。

## 单独提供

- [J2ME 100 Games](https://github.com/agneay/j2me-100-games) 的八款可选 JAR 按 MIT 许可原样提供。Copyright (c) 2026 Agneay B Nair and the J2ME Game Archive contributors。许可见游戏包的 LICENSE.txt。自制示例适用仓库的 GPL-3.0-only，游戏包附 COPYING。
- [Eclipse Temurin](https://adoptium.net/)、[vmrp](https://github.com/vmrp/vmrp.github.io) 和 [EKA2L1](https://github.com/EKA2L1/EKA2L1) 在对应功能需要时另行获取。WebView2 Runtime 和 Android SDK 由本机环境提供。独立 [SDLPAL](https://github.com/sdlpal/sdlpal) 兼容入口只在本机有匹配版本与数据时可用。
- 公开发行包不包含厂商固件、商业游戏、个人保存的游戏库或账户数据。
