# 豆单

给 Blue Bottle 咖啡豆用的冲煮助手：每支豆子在 Breville Barista Express 870 加 Niche 磨豆机上怎么做意式，用 V60 怎么手冲，用摩卡壶怎么煮。这是个人工具，与 Blue Bottle 无关。

- **网页版**：<https://privatebrycehao.github.io/doudan/>。在手机浏览器里选“添加到主屏幕”，之后可以像 App 一样打开，没有网络时也能用。
- **安卓安装包**：<https://privatebrycehao.github.io/doudan/doudan.apk>，版本 3.3。它把同一个页面包进 WebView，没有申请联网权限。这个安装包只做过文件校验，还没有在真机上装过。

## 能做什么

- 19 支豆子：名字、袋子上的风味、介绍、烘焙度。
- 意式、手冲、摩卡壶三套参数：粉量、水量或比例、Niche 刻度、水温、时间。官网给了比例的按官网，没给的按烘焙度推算，页面上会写明是哪一种。
- 摩卡壶默认按 3 杯份的壶算（粉槽 16 g、水 150 g），可以改成自己称出来的数。官网没有按豆子给摩卡壶参数，每支豆子适不适合是按烘焙度判断的。
- 跟着做的计时：意式看萃取秒数，手冲按段提示倒水，摩卡壶从上火计到离火。
- 做完打分（偏酸、正好、偏苦），下一次的刻度跟着调。记录只存在本机浏览器里。
- 可以加自己的豆子，可以校准自己这台 Niche 的基准刻度。

## 目录

| 路径 | 内容 |
| --- | --- |
| `src/index.src.html` | 页面源码，只有一个文件：样式、豆子数据、逻辑都在里面 |
| `fonts/` | 两款内嵌字体和它们的 OFL 许可 |
| `tools/make.py` | 生成 `dist/index.html`（单文件，字体内嵌）和 `docs/` |
| `tools/build_apk.py` | 不用 Android SDK，直接写出 APK：dex、二进制清单、资源表、v2 签名 |
| `tools/verify_apk.py` | 独立重读 APK：签名、zip 结构、dex 校验和、逐条字节码 |
| `tools/test_flow.py`、`test_recipes.py`、`test_moka.py`、`test_hosted.py` | 用无头 Chromium 把流程走一遍，打印每支豆子的参数，走一遍摩卡壶的计时和反馈，检查线上版本断网后还能打开 |
| `docs/` | 构建产物，GitHub Pages 从这里发布 |

## 自己构建

```sh
pip install pillow playwright && playwright install chromium
python3 tools/make.py
python3 tools/test_flow.py && python3 tools/test_recipes.py && python3 tools/test_moka.py && python3 tools/test_hosted.py
```

安装包需要签名密钥，密钥不在仓库里。第一次构建先生成一把：

```sh
mkdir signing
openssl req -x509 -newkey rsa:2048 -nodes -keyout signing/key.pem -out signing/cert.pem -days 10000 -subj "/CN=doudan"
python3 tools/build_apk.py && python3 tools/verify_apk.py
```

换一把密钥签出来的安装包不能覆盖安装旧版，要先卸载旧版。

## 资料来源

见 [SOURCES.md](SOURCES.md)。豆单和介绍是 2026 年 12 月 25 日按 Blue Bottle 美国官网转述的，摩卡壶的做法是 12 月 27 日读的，都不会自动更新。袋子插图和图标是这个项目自己画的，不是官方包装。
