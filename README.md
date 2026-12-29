# 拾光模拟器 · Shiguang

在 Windows 桌面放一部能按、能拖动的经典手机。选好机型，打开游戏，游戏库和窗口边框就会收起。可以点手机按键，也可以用电脑键盘操作。

**[下载 Windows x64 版](https://github.com/LiMuWan/shiguang-emulator/releases/latest/download/Shiguang-Windows-x64.zip)**　·　**[下载游戏包](https://github.com/LiMuWan/shiguang-emulator/releases/latest/download/Shiguang-Games.zip)**　·　[版本说明与校验值](https://github.com/LiMuWan/shiguang-emulator/releases/latest)　·　[完整使用指南](emulator/README.md)

<p align="center">
  <img src="emulator/nokia.png" height="290" alt="诺基亚 6300 上的星际穿梭">
  <img src="emulator/n95.png" height="290" alt="诺基亚 N95 银色滑盖">
  <img src="emulator/n96.png" height="290" alt="诺基亚 N96 黑色滑盖">
  <img src="emulator/samsung.png" height="290" alt="三星 D900 上的九宫灯">
  <img src="emulator/moto.png" height="290" alt="摩托罗拉 RAZR V3i 上的 Java ME 游戏">
</p>

## 第一次玩

1. 在 Windows 10 或 11 x64 上**完整解压** `Shiguang-Windows-x64.zip`，双击文件夹中的 **拾光模拟器.exe**。保留旁边的子目录。程序未签名，下载后可用 `Get-FileHash .\Shiguang-Windows-x64.zip` 与发行页的 SHA256SUMS.txt 核对。
2. 点左上角的机型下拉框，搜索 N95 或 N96。先试内置的「星际穿梭」，用左右键躲避陨石，按 5 冲刺。这一步可以离线完成。
3. 想试 RPG，可解压独立游戏包，把 `java-me/PocketSaga.jar` 拖到游戏库，点击运行。首次按提示准备 Java 环境，按 5 开始。另有 [8 款 Java ME 游戏的按键表和 5 份自制示例](game-packages/README.md)。

悬浮机身使用 [Microsoft WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/)。缺少这个组件时，会在普通浏览器窗口打开。

| 想做什么 | 操作 |
|---|---|
| 移动、缩放手机 | 拖动听筒或机身空白处，滚动滚轮调整大小，Ctrl + 0 复位 |
| 开关置顶 | 双击听筒或按 P，偏好会自动保存 |
| 操作手机 | 方向键移动，Enter 确认，Q / E 对应左右软键。支持按住、连按和组合键 |
| 打开百宝箱 | 待机按 0，再按 #。左软键导入本机 JAR，上下选择，按两次中键查看详情并启动 |
| 放大、换机、退出 | Z 放大屏幕，H 打开工具，Esc 或红色挂机键返回游戏库 |

![拾光的机型选择、屏幕和游戏库](emulator/preview.png)

## 支持范围

五款机型共用运行引擎。选中的外观决定屏幕布局和按键，塞班系统版本由单独配置的虚拟设备决定。

| 类型 | 如何运行 |
|---|---|
| [Java ME](emulator/java/README.md) | 导入 JAR。首次准备时下载并校验约 44 MB 的固定版本 Java 17 运行库。部分厂商接口和 3D 游戏存在兼容性限制 |
| MRP | 导入 MRP，首次准备需要联网获取 vmrp。可以用自制的「九宫灯」试按 1、5、8 |
| [Android](emulator/droid/README.md) | 需要本机 Android SDK 和可用的 AVD，支持单个完整 APK。第三方 APK 的实机兼容性尚未验证 |
| [塞班与 N-Gage](emulator/README.md#塞班与-n-gage) | 需要 EKA2L1 和自行提供的兼容固件。SIS、SISX 及 N-Gage 需匹配系统和依赖。已在 5320 虚拟设备验证二代客户端操作，尚未验证二代 RPG 可玩性 |

请只导入可信且有权使用的文件。公开下载不含厂商固件、商业游戏或个人存档。[百宝箱离线版](emulator/README.md#百宝箱离线版)使用本机 Java 游戏库，不接入移动梦网、短信或计费服务。QQ 仅提供入口，不提供旧版账号服务。

## 源码与硬件

| 目录 | 内容 |
|---|---|
| [emulator](emulator) | 桌面宿主、网页界面、按键映射、运行引擎适配与自动测试 |
| [game-packages](game-packages) | 单独保存可分发的安装包、来源、许可和逐文件 SHA-256 |
| [K21 原型说明](K21.md) | 直板按键手机的[电路与键盘](hardware)、[网页样机](preview)、[安卓桌面](android)、[旧平台示例](retro)和[系统设计](system)。原型尚未完成整机打样和量产验证 |
| [tools](tools) | 公开文件检查与 Windows 打包脚本 |

从源码构建请看[贡献指南](CONTRIBUTING.md)。另见[更新记录](CHANGELOG.md)、[安全说明](SECURITY.md)及[第三方许可](THIRD_PARTY.md)。

原创代码使用 [GPL-3.0-only](LICENSE)。第三方依赖和独立游戏保留各自的许可证。项目与所示手机品牌及游戏发行方无隶属关系。
