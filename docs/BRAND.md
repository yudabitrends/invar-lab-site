# 品牌规范

品牌值的唯一来源是 `data/lab.yaml`。本文档说明这些值怎样使用。

## 名称与文字

| 项目 | 值 | 说明 |
|---|---|---|
| 正式名称 | INVAR Lab | 大小写固定，中英文页面相同 |
| 中文名 | 未确定 | 不翻译，不显示占位文字 |
| 品牌副标题 | Learning · Information · Structure | 分隔符是间隔号 `·`（U+00B7），两侧各一个空格 |
| 副标题中文描述 | 学习 · 信息 · 结构 | 用于中文页面，不是机构中文名 |
| 英文标语 | Many domains. One structure. | 英文首页 |
| 中文标语 | 生命不息，理论不止 | 创始人座右铭，不是英文标语的译文 |
| 描述 | Mathematical Foundations and Scientific Discovery | 中文为“数学基础与科学发现”，待站长审核 |
| 组织性质 | Independent Research Group / 独立科研团队 | 不称法人、大学官方机构或雇主 |

旧版 Logo 图片写的是 “Learning · Inference · Structure”，已作废。构建后的内容检查会拦截这一写法。

## Wordmark

品牌只有文字标，没有图形商标。

- **INVAR**：粗体衬线字，学院蓝。
- **Lab**：常规字重衬线字，灰色，与 INVAR 同字号。
- 下方一条细线，线下是副标题，字距加宽。

### 当前实现是临时稿

Wordmark 现在用系统衬线字体排版，字体栈为 `Charter, "Bitstream Charter", Georgia, Cambria, "Times New Roman", serif`。站点不分发任何字体文件，所以不同系统上的字形会有差别：macOS 多为 Charter，Windows 多为 Georgia。

这是任务书允许的临时做法，**需要站长审核**。如果要让字形在所有设备上一致，有两条路：

1. 选一款许可允许的开源衬线字体，把 wordmark 转成 SVG 轮廓，并在仓库里保留字体许可证。
2. 自托管该字体的 WOFF2 子集文件。

两条路都需要先确认字体许可，由站长决定。不得复制 TReNDS 商标、任何校徽或第三方字形资产。

### 文件

| 文件 | 用途 |
|---|---|
| `static/img/wordmark.svg` | 浅色背景用 |
| `static/img/wordmark-dark.svg` | 深色背景用 |
| `static/img/wordmark-mono.svg` | 单色（黑），用于印刷或单色场合 |
| `static/img/wordmark-preview.png` | 1600×560 预览图，由脚本生成 |
| `static/img/og.png` | 1200×630 社交分享图，由脚本生成 |
| `static/favicon.svg` | 站点图标：学院蓝底上的衬线字母 I |
| `static/favicon.ico` | 32×32，由脚本生成 |
| `static/apple-touch-icon.png` | 180×180，由脚本生成 |

三个 SVG 都带 `<title>` 和 `<desc>`，可访问名称为 “INVAR Lab”。

页眉、页脚和首页大标题里的 wordmark 是 HTML 文字（`.brand-invar` 与 `.brand-lab`），不是图片，因此可缩放、可选中、对读屏软件可读。

改了 SVG 之后重新生成位图并提交：

```bash
node scripts/render-brand.mjs
```

位图的字形取决于运行脚本的机器。当前提交的位图在 Windows 上生成，字体为 Georgia。

站长提供的旧 PNG（`INVAR Lab Academic Wordmark.png`，含 Inference 字样）没有放进本仓库，也不会发布。

## 颜色

| 名称 | 色值 | 用途 |
|---|---|---|
| Academic Navy | `#163961` | INVAR、标题、链接、按钮 |
| Invar Grey | `#777C82` | 大字号的 Lab、装饰线 |
| Paper White | `#F7F8FA` | 页面背景 |
| Ink Black | `#17202A` | 正文 |

Invar Grey 在 Paper White 上的对比度约为 4.0:1，只够大字号（24px 及以上）使用。小字号的灰色文字改用更深的 `#555B63`，页眉里 24px 的 Lab 用 `#6A7076`。

深色模式下背景为 `#0F1620`，正文 `#E6E9EE`，强调色 `#9DBBE0`。全部色值定义在 `assets/css/main.css` 顶部的 CSS 变量里。

对比度由 axe-core 在浅色和深色两种模式下自动检查，结果见 `docs/QA.md`。

## 字体

- 正文：`-apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif`
- 英文标题与 wordmark：上面的系统衬线字体栈
- 中文标题：用正文的无衬线字体栈。Windows 自带的中文衬线字体在标题字号下效果不好。

## 版式原则

- 宽松留白，清晰的衬线标题，文字为主。
- 首页的装饰线条是本地内联 SVG，只在宽屏显示，对读屏软件隐藏。
- 不用外部图库、虚构的实验室照片、背景视频、轮播、动画噱头或无意义的渐变。
- 不使用任何大学、医院、研究所的 Logo，除非取得授权。
