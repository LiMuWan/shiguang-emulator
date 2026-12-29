# 参与拾光开发

## 从源码构建桌面版

准备 Windows x64、Git、64 位 CPython 3.12、JDK 17 或更高版本、Chrome 稳定版和 .NET Framework 4.x 的 64 位 C# 编译器。确保 `javac` 在 PATH 中。构建脚本使用系统 Chrome，体验悬浮机身还需要 WebView2 Runtime。

```powershell
git clone https://github.com/LiMuWan/shiguang-emulator.git
cd shiguang-emulator
$env:PYTHONUTF8 = "1"
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -B tools/release.py
```

构建以 **Git 索引** 为准。在干净的克隆中直接运行即可。测试本地改动前先用 `git add` 暂存所需文件，检查 `git diff --cached --stat`。未跟踪文件及仅在工作区修改的内容不会进入临时构建目录。

脚本依次执行公开清单检查、K21 与安装包检查、延迟工具自测、塞班适配测试、浏览器测试和 Java、桌面程序编译。构建完成后检查压缩包结构、CRC 和游戏文件哈希，输出在 `dist`。源码内的 APK 和自制安装包有独立构建流程，常规桌面打包使用已核对的版本。要重建这些示例，请参阅 [K21 说明](K21.md)、[android](android) 和 [retro](retro)。

## 调试与复测

在仓库根目录执行以下命令，最后一条会打开一个测试窗口。

```powershell
.\.venv\Scripts\python.exe -B tools/check_public.py
.\.venv\Scripts\python.exe -B emulator/java/build.py
.\.venv\Scripts\python.exe -B emulator/build.py --desktop-only
.\.venv\Scripts\python.exe -B emulator/server.py
```

要测试发行包，完整解压 Windows ZIP，在解压出的拾光模拟器目录使用安装了开发依赖的 Python 运行 `python -B tests/desktop.py --exe 拾光模拟器.exe`。已准备好 MRP 和 Java 环境时，可加 `--games`。请在有交互桌面的电脑运行。额外设备测试和限制见[使用指南](emulator/README.md)。

## 提交改动

- 报告问题时提供 Windows 版本、显示缩放比例、外观机型、引擎及分辨率、最小复现步骤与预期结果。优先使用九宫灯或按键实验室复现。
- 合并请求请说明改动和验证结果。按键改动要覆盖按下、长按、组合、松开及失焦。界面改动请附无个人信息的截图。
- 不要提交固件、账号、存档、签名密钥、运行时缓存或未获分发许可的安装包。新增可分发示例须记录来源、版本、许可证及 SHA-256，并更新清单和检查脚本。
- 原创贡献按 GPL-3.0-only 提交。保留第三方许可和修改记录。安全问题请按[安全说明](SECURITY.md)私下报告。
