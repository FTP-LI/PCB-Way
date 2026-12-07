# PCB-Way

**本地阅读从[index.html](../index.html)开始。** 首页先讲硬件读图，再进入电调与FOC基础、集成驱动芯片和实板拆解。

从STM32H7的供电与FMC外存，到RK3566、RK3588的LPDDR4/4X布线和首板验证。主线分11章，RV摄像机与OpenIPC单列为选学支线。另设[机器人硬件番外分类与参考工程](../学习手册/机器人硬件番外/RM分类.html)，可从9类硬件功能进入原图与配套固件。

**[在线阅读高速PCB设计学习路线](https://ftp-li.github.io/PCB-Way/)**

[下载main分支离线阅读包](https://github.com/FTP-LI/PCB-Way/archive/refs/heads/main.zip)，解压后打开[手册首页](../index.html)。页面内可以检索原件、放大字节组并按章观看视频。公开副本链接到资料发布方；本机完整资料库支持直接跳到归档PDF的指定页。

## 视频从哪里开始

| 学习阶段 | 直接观看 | 对照工程 |
|---|---|---|
| 嘉立创EDA入门 | [第8集原理图设计](https://www.bilibili.com/video/BV16s4y1r77N/) → [第10集布局](https://www.bilibili.com/video/BV1dV4y1a7g2/) → [第12集设计收尾](https://www.bilibili.com/video/BV1JX4y1i7BY/) | 读连接器位号、封装、布线与生产输出 |
| STM32外部SDRAM | [Phil’s Lab第80课，08:29开始看PCB](https://www.youtube.com/watch?v=h28D4AaPSjg&t=509s) → [16:59看读写测试](https://www.youtube.com/watch?v=h28D4AaPSjg&t=1019s) | 核对W9825G6KH的SDCLK、位宽和片选 |
| RK3566与RK3588 | [TI回流路径](https://www.ti.com/en-us/design-development/educational-resources/video/6307562268112) → [RK3588字节分组](https://www.bilibili.com/video/BV1nP411h7zp/?p=13) → [Altium中国差分等长直播回放](https://www.bilibili.com/video/BV1kb4y1T7ts/) | 对照RK3566-devkit的A通道与SuperPixel六层板的DQ、DQS和地孔 |

[视频课程与逐章观看顺序](../学习手册/视频课程与逐章观看顺序.html)收录分集目录、时间点和选购说明。[硬件设计指南与逐章阅读索引](../学习手册/硬件设计指南与逐章阅读索引.html)可查适用芯片与PDF页序。[公开资料清单](../资料归档/公开资料清单.json)记录来源与本地归档件的SHA-256。H7MS-Core-A1本机工程、审阅PDF和分析笔记仅在持有原件的本地工程中使用。

全书各模块的主要目标、阅读顺序和自查题见[全书模块与学习目标](../学习手册/全书模块与学习目标.html)。
