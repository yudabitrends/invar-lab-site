# 本地验收报告

- 日期：2026-12-07（本地时间，UTC+8）
- 提交：无。代码尚未提交，`release.json` 的 `commit` 为 `uncommitted`
- 级别：`LOCAL_READY`
- 范围：只有本地构建和本地测试。没有任何部署，没有任何线上测量

## 环境

| 项目 | 值 |
|---|---|
| 系统 | Windows 11，Git Bash |
| Hugo | 0.171.1 |
| Node.js / npm | 26.14.0 / 11.21.3 |
| Python | 3.12.15 |
| Playwright | 1.65.2，Chromium |
| axe-core/playwright | 4.14.1 |

## 结果

| 项目 | 命令 | 结果 |
|---|---|---|
| 单元测试 | `python -m unittest discover -s tests/python` | 44 项，全部通过 |
| 构建与静态检查 | `bash scripts/build.sh` | 返回 0 |
| 外部依赖 | `scripts/check-deps.py public` | 30 个 HTML、1 个 CSS、2 个 JS、4 个 SVG，无违规 |
| 内部链接 | `scripts/check-links.py public` | 30 个页面，884 处引用全部可解析 |
| 内容与 SEO | `scripts/check-content.py public` | 通过 |
| 浏览器测试 | `npx playwright test` | 244 项：241 通过，3 按设计跳过，0 失败 |
| 可复现 | 源文件复制到空目录后重建 | 目录哈希相同 |

## 产物

| 项目 | 值 |
|---|---|
| 文件数 | 50 |
| 总字节数 | 314,774 |
| 目录哈希（SHA-256） | `7c100309b620331a27d363d29dee03c2e8f48d33018783736f742cfcde3ba071` |
| 页面 | Hugo 统计：英文 19 页，中文 17 页（含 404 页、RSS、站点地图等输出）。HTML 文件共 30 个 |
| 首页请求合计 | 26,792 字节，未压缩，4 个请求 |

逐文件哈希在 `build/release-manifest.json`（不入库）。

## 没有做的事

| 项目 | 状态 | 原因 |
|---|---|---|
| 全新 `git clone` 后构建 | NOT RUN | 尚未提交 |
| GitHub Actions CI | NOT RUN | 仓库尚未推送 |
| 生产发布 | BLOCKED | 没有账号、平台项目和密钥 |
| HTTPS、证书、DNS | BLOCKED | 没有域名 |
| 两个平台内容一致性 | BLOCKED | 没有部署 |
| 大陆与海外可达性、性能 | BLOCKED | 没有线上站点 |
| Firefox、WebKit | NOT RUN | 只安装了 Chromium |
| 读屏、缩放、真机 | NOT RUN | 需人工 |

## 验收中发现并修复的问题

| 问题 | 怎么发现的 | 修复 |
|---|---|---|
| 页面日期按本地时间写成 12 月 7 日，按 UTC 仍在未来，页面没有生成 | 首次构建只出了 8 页 | 页面日期统一为创立日 12 月 6 日 |
| Hugo 默认生成的 `/en/` 跳转页带主域名的绝对地址 | 检查构建产物 | 关闭默认语言跳转页 |
| `site.Sites` 在 Hugo 0.171 中已移除 | 构建报错 | 改用 `hugo.Sites` |
| `@import url(...)` 被依赖检查重复报告两次 | 单元测试 | 修正正则匹配的去重 |
| 桌面端首页的装饰线条压住 wordmark 的 Lab | 截图目检。自动测试查不出 | 缩小装饰并只在不会重叠的宽屏显示 |

## 同日后续

以上是提交前的本地验收记录，保持原样。之后发生的事：

| 项目 | 结果 |
|---|---|
| 提交 | `539f57b`，作者邮箱为 GitHub 的 noreply 地址 |
| 推送 | 已推送到 `yudabitrends/invar-lab-site` 的 `main`。仓库公开，由站长决定 |
| 提交后的产物 | 50 个文件，314,828 字节，目录哈希 `702e9b1b301b1ee0ee4f2a8b5fee6e7c3ad8c57fc04e9f63087cedeb89ee69be` |
| 全新 `git clone` 后构建 | PASS。从 GitHub 克隆后构建返回 0，目录哈希同上 |
| GitHub Actions CI | PASS。第 1 次运行结论为 success，12 个步骤全部成功。https://github.com/yudabitrends/invar-lab-site/actions/runs/47706836219 |
| 生产发布 | 仍未进行 |
