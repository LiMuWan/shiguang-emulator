# 拾光系统移植说明

以 SC668S-CN 的 Android 13 厂商 BSP 为底座，保留电话、IMS、短信、相机、系统文件选择器、通讯录、输入法、蓝牙、Wi-Fi、权限管理、安全更新和恢复环境。以 K21Home 作为 HOME 候选，不附带商店、信息流和常驻游戏服务。当前交付包含应用、输入和产品合并片段，缺厂商引导程序、内核树、HAL、固件、签名材料及实机，无法直接烧写。

## 开发机先试

1. Android 8.0 及以上兼容设备，可直接安装 `android/out/K21-debug.apk`，或在项目根目录执行 `adb install -r android/out/K21-debug.apk`。先用普通应用方式打开，保持原桌面可返回。应用名为拾光 K21。撤销前先在系统设置切回原桌面，再卸载 `cn.shiguang.k21`。
2. 输入 `adb shell am start -n cn.shiguang.k21/.Home`，数字 1 到 6 直达，方向选中、确定进入、右软返回。数字 2、4、6、8 控制蛇，5 暂停或重开。工具里有按键测试，系统保留的电源、电话和返回键须另用 getevent 检查。
3. 拨号、相机、通讯录、系统时钟、设置调用当前系统应用。系统相机负责实际拍摄和保存，桌面不自行获取相机、通讯录、网络或发起通话权限。应用列表展示已安装、已导出的启动入口，能否全程用键盘取决于目标应用。保留触摸兜底。
4. 使用 Python 3.10+、JDK 17 或更高版本、Android SDK Platform 35 和 Build Tools 35.0.0 在 Windows 重建，运行 `python android/build.py --sdk C:\Android\Sdk --jdk C:\Java\jdk-17`。采用用户目录 .android 下单独生成的测试证书，密码公开，只用于开发。SDK 35 是编译环境，BSP 目标为 Android 13。测试逻辑可单跑 `python android/build.py --test-only`。

## BSP 合并

* 合并前向模组厂索取该料号、该板版本支持电话和 VoLTE 的 Android 13 BSP、签名升级流程、双 ABI 镜像、QUP 配置、屏驱初始化表、Camera HAL 调校文件、热管理和外置充电器接口说明。第一块开发板先验证 `adb shell getprop ro.product.cpu.abilist`，如用旧版 MRP 二进制需包含 armeabi-v7a，ARM64 CPU 本身无法保证这一点。
* 将本目录的 mk、bp 和 kl 放在设备产品目录，拷贝 APK 为同目录 K21Home.apk，由产品构建重签。把 k21-app 替换为已创建的专用应用证书配置，不要使用平台密钥签旧运行库。将 k21.mk 合并到产品 mk。密度 240 使宽度为 320 dp，若有 ro.sf.lcd_density 重复属性，合并到厂商唯一设置处。屏幕刷新率和实际 LCD 时序由屏驱控制。
* 合并 kernel.fragment，并核实供应商内核支持 GPIO_PCA953X_IRQ。将 k21-keys.dtsi 的 k21_i2c、tlmm 对应到厂商真实标签，QUP0 SE0 从 UART 改为 I²C，SDA/SCL 为 GPIO0/1，GPIO2 输入低电平中断。补入该 BSP 的 pinctrl、时钟及供电依赖，禁止 UART00 同时占用。若总线波形不合格先降到 100 kHz。使用现有 pca953x 驱动，禁止再用用户态轮询同一端口。
* 先以 10 ms 稳定窗验证，使用实际 IRQ 到 input_event 时间分布确认内核节拍影响。老化件回跳超窗则复测 15/20 ms；不要以简单限频吞掉组合键。每个键有独立 gpio-keys 状态。长按导航由系统生成，游戏以按下/释放状态为准。侧面 PWRKEY 是单独的 PMIC 键。确认关屏后电源恢复、松键、唤醒首键及总线错误恢复，防止按键保持。
* `adb shell getevent -pl` 核实设备名为 k21-keypad，否则依实际设备名调整 .kl 文件名。用 `adb shell dumpsys input` 核实选中的 .kl，`adb shell getevent -lt` 对照 input.csv，尤其检查 STAR、POUND、方向键同时按。Android 默认右软为 BACK。旧游戏由运行时将其转为右软，不能全局劫持挂断和紧急电话。
* 开发镜像保留回退桌面，由设置选择默认 HOME。刷机只使用模组厂对应版本的分区包和说明，先验证救砖和旧版回滚。量产前完成 release 签名、AVB、SELinux enforcing、禁用出厂调试、密钥与升级演练。不可直接抹除射频校准、基带或身份分区。
* 中文输入初期用 BSP 软输入法，实体 T9 拼音联想未实现。若补做，使用独立 InputMethodService，在编辑框内接收数字键，游戏画布禁用组合输入。给拨号、短信、通讯录、相机设置厂商键盘焦点和实机快门适配。

参考 [Linux GPIO 按键](https://github.com/torvalds/linux/blob/master/Documentation/devicetree/bindings/input/gpio-keys.yaml)、[GPIO 扩展驱动](https://github.com/torvalds/linux/blob/master/drivers/gpio/gpio-pca953x.c)、[AOSP 键位文件](https://source.android.com/docs/core/interaction/input/key-layout-files)、[Android 公开 Intent](https://developer.android.com/guide/components/intents-common)。
