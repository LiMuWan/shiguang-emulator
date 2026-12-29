# 在电脑上运行 APK

APK 模式把游戏安装到本机的 Android Studio 虚拟设备（AVD），并在游戏窗口里显示该虚拟设备的画面。APK 检查和界面不依赖 JDK 或 aapt。实际运行仍需要 Android 系统镜像和 Emulator。安装包中不含 Google SDK、系统镜像或许可证。

## 第一次使用

1. **已有 AVD**。打开一台专门用于游戏的本机虚拟设备，等安卓桌面出现并解锁。也可以从应用选择已建的 AVD 并启动。不要在游戏虚拟机中存放私人资料或登录个人账号，画面会包含虚拟机的通知和弹窗。
2. **尚无 AVD**。从 [Android Studio 官方页面](https://developer.android.com/studio) 取得软件，在 SDK Manager 确认已有 Android Emulator 和 Android SDK Platform-Tools。用 [Device Manager 的创建虚拟设备功能](https://developer.android.com/studio/run/managing-avds) 新建手机，例如命名为 `K21_Games`。可先用 Android 13（API 33）的适配本机 CPU 的小屏镜像测试，屏幕越大，截图传输通常越慢。下载量取决于所选镜像，可能达到 GB 级。许可条款需本人阅读并决定是否接受。应用不会代为接受、下载、安装或修改系统虚拟化设置。
3. 打开内置的「拾光 K21」或导入可信来源的单个 APK，确认安装。首次冷启动会比后续打开游戏慢。K21 的入口是 `cn.shiguang.k21.Home`，进入桌面后按 2 再按 1 玩贪吃蛇。
4. 想保留游戏存档时，在 Android Studio 手动启动专用 AVD。应用内启动采用 [只读实例](https://developer.android.com/studio/releases/emulator) 加 [冷启动参数](https://developer.android.com/studio/run/emulator-commandline)，退出整个虚拟机后不能依赖临时数据留存。关闭游戏会尝试停止对应应用，保留虚拟机窗口，不卸载应用或清除数据。

## 操作和限制

* 方向键对应安卓方向键，长按自动重复。确认键是 DPAD_CENTER，左软键是菜单，右软键是返回，绿键映射为手柄 A。红键由电脑端的退出逻辑处理。数字、星号、井号是安卓原生键码。具体游戏可能只响应触屏。
* 点一下画面发送单点触摸。拖动后松开，按起止坐标和耗时发送一条直线滑动。长按松开发送原地长按。暂不支持实时轨迹、多指或需要精确组合按下与抬起时序的动作游戏。安卓键盘使用完整按键事件，不能等同于实体键盘全键无冲。
* 只支持触屏的游戏，可在运行时打开游戏右侧的更多菜单，选择「触屏映射」。依次选键并点击截图里对应的位置，最后保存。按键会模拟一次点击。若游戏更改横竖屏或调整按钮位置，需要重新标定。
* 使用 [ADB 的 PNG 屏幕截图](https://developer.android.com/tools/adb) 取回最近一帧，仅保存在内存中。画面采集与按键分开处理，目标上限 24 帧/秒，实际帧率受镜像分辨率、虚拟化和电脑负载影响。声音由 Android Emulator 自己播放。
* 应用只接受本机 ADB 默认端口，限定 `emulator-5554` 等合规偶数端口序列号。核对本地 [Emulator 控制台](https://developer.android.com/studio/run/emulator-console)、虚拟硬件属性和连接编号。USB 真机、无线 ADB 地址及非标准第三方模拟器不会作为目标。发现多台 AVD 时拒绝自动选择。检测和确认时绑定虚拟机序列号与连接编号，若发生变更会要求重新确认。
* 只处理有 MAIN 与 LAUNCHER 入口的完整单文件 APK。应用库上限 256 MB。导入时检查二进制清单、包名与活动名，不解压执行 APK。签名、系统版本和原生库兼容性由虚拟机安装程序裁决。清单解析通过不表示 APK 来源可信。
* 为避免覆盖其他应用，只有已安装 APK 与文件内容一致时才复用。若检测到同包名不同文件，请选择另一台空白游戏 AVD。安装不自动授予运行时权限，也不降级系统的安装限制。

## 常见情况

| 现象 | 处理方式 |
|---|---|
| 找不到模拟器 | 手动运行一台 AVD，确认使用新版本 Platform-Tools 和本机默认 ADB 端口 5037。SDK 自动搜索 `ANDROID_HOME`、`ANDROID_SDK_ROOT` 和 Windows 默认目录 `%LOCALAPPDATA%\Android\Sdk` |
| 运行中的虚拟机不止一台 | 只保留专用游戏 AVD，或在启动应用前于本次 PowerShell 进程设置 `$env:K21_AVD_SERIAL='emulator-5554'`，换成对应的本机序列号 |
| 开机慢或无法启动 | 在 Android Studio 查看报错并参考 [官方虚拟化加速说明](https://developer.android.com/studio/run/emulator-acceleration)。如用自定义设备目录，请检查 `ANDROID_AVD_HOME` |
| 显示 ABI 不兼容 | 选支持该 APK 的 [Android ABI](https://developer.android.com/ndk/guides/abis) 的镜像。仅带 ARM 原生库的老游戏在部分 x86 镜像上无法运行 |
| APK 依赖其他文件、商店服务或旧服务器 | 当前不装拆分包、XAPK、OBB，无法重建关服游戏或替代所需的商业服务 |

## 开发者复验

使用 Python 3.12，从 `emulator` 目录运行。前三条不安装 APK，不启动虚拟设备。

```powershell
python -m droid.runner
python -m droid.runner --inspect games/K21-debug.apk
python -m droid.check
```

如需启动已创建的设备，执行 `python -m droid.runner --boot K21_Games`，名称必须存在于本机列表。

**本次验证**　已解析随附的真实 APK，识别最低 API 26、包名和入口。无 SDK 的 Windows 电脑上，启动会显示中文配置提示并返回空画面。本机回环测试使用模拟的 ADB 服务，涵盖安装数据、入口命令、PNG、按键、点击、滑动、退出、同名包保护及错设备拒绝等，17 项离线检查通过。另用 Chrome 和本地服务连接模拟的 ADB，检查了取消安装、切换设备时拒绝安装、黑边过滤、按键映射及退出。当前主机没有已安装的 Android Emulator 与系统镜像，尚未实测 AVD 开机、APK 安装和运行画面，也没有安卓性能数据。
