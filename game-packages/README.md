# 拾光 · 游戏与测试安装包

[一键下载游戏包](https://github.com/LiMuWan/shiguang-emulator/releases/latest/download/Shiguang-Games.zip) · [核对 SHA-256](SHA256SUMS.txt)

## 自制程序

[samples](samples) 提供五份可独立导入的示例。九宫灯有 Java ME 和 MRP 两个版本，按键测试也分别提供 JAR 和 MRP。K21-debug.apk 是用于 Android 虚拟设备的调试版本。对应源码见仓库中的 retro、android 和 emulator/java/demo。自制程序使用 GPL-3.0-only，发行包根目录附有许可全文。

## 可选的八款 Java 游戏

收录 [J2ME 100 Games](https://github.com/agneay/j2me-100-games) 的八款英文原创游戏，版本均为 1.0.0。每款游戏独立运行。适用于支持 MIDP 2.0 的 Java ME 环境。

## 开始游戏

打开拾光，点击「导入游戏与应用」，从 [java-me](java-me) 文件夹选择一个或多个 JAR 文件。也可以将这些 JAR 拖到游戏库。进入游戏后按 5 开始，按 * 暂停。

| 游戏 | 常用按键 | 上游源码及发行记录 |
| --- | --- | --- |
| [Dungeon Quest](java-me/DungeonQuest.jar) | 2、4、6、8 移动，# 切换地图 | [源码](https://github.com/agneay/j2me-100-games/tree/game-015-v1.0.0/games/015-dungeon-quest) · [发行包](https://github.com/agneay/j2me-100-games/releases/tag/game-015-v1.0.0) |
| [Monster Duel](java-me/MonsterDuel.jar) | 方向键选择伙伴，5 确认 | [源码](https://github.com/agneay/j2me-100-games/tree/game-026-v1.0.0/games/026-monster-duel) · [发行包](https://github.com/agneay/j2me-100-games/releases/tag/game-026-v1.0.0) |
| [Island Dig](java-me/IslandDig.jar) | 5 挖掘，# 打开指南针 | [源码](https://github.com/agneay/j2me-100-games/tree/game-037-v1.0.0/games/037-island-dig) · [发行包](https://github.com/agneay/j2me-100-games/releases/tag/game-037-v1.0.0) |
| [Lost Keep](java-me/LostKeep.jar) | 2、8 选择，5 执行 | [源码](https://github.com/agneay/j2me-100-games/tree/game-047-v1.0.0/games/047-lost-keep) · [发行包](https://github.com/agneay/j2me-100-games/releases/tag/game-047-v1.0.0) |
| [Pocket Saga](java-me/PocketSaga.jar) | 方向键走路，5 确认 | [源码](https://github.com/agneay/j2me-100-games/tree/game-058-v1.0.0/games/058-pocket-saga) · [发行包](https://github.com/agneay/j2me-100-games/releases/tag/game-058-v1.0.0) |
| [Arena Champion](java-me/ArenaChampion.jar) | 2、8 格挡，5、6 进攻 | [源码](https://github.com/agneay/j2me-100-games/tree/game-068-v1.0.0/games/068-arena-champion) · [发行包](https://github.com/agneay/j2me-100-games/releases/tag/game-068-v1.0.0) |
| [Deep Crawl 3D](java-me/DeepCrawl3D.jar) | 4、6 转向，2 前进，# 切换地图 | [源码](https://github.com/agneay/j2me-100-games/tree/game-078-v1.0.0/games/078-deep-crawl-3d) · [发行包](https://github.com/agneay/j2me-100-games/releases/tag/game-078-v1.0.0) |
| [Spell Deck](java-me/SpellDeck.jar) | 4、6 选牌，5 出牌，# 结束回合 | [源码](https://github.com/agneay/j2me-100-games/tree/game-088-v1.0.0/games/088-spell-deck) · [发行包](https://github.com/agneay/j2me-100-games/releases/tag/game-088-v1.0.0) |

## 署名与许可

Copyright (c) 2026 Agneay B Nair and the J2ME Game Archive contributors

上述 JAR 文件按原发布内容收录，没有修改。八款游戏均采用 [MIT 许可](LICENSE.txt)。再次分发时，请连同版权声明和许可全文一起保留。完整项目含共享代码，可从上表对应的发行版本获取。

[SHA256SUMS.txt](SHA256SUMS.txt) 列出 13 个游戏和测试安装文件的校验值。下载来源也可在 [J2ME 100 Games 下载页](https://agneay.github.io/j2me-100-games/download/) 核对。
