# QA：方法与实测结果

状态用四种：**PASS**（实测通过）、**FAIL**（实测失败）、**BLOCKED**（缺少外部条件，无法执行）、**NOT RUN**（没有执行）。没有实测的项目不标 PASS。

## 怎样运行

在仓库根目录，Git Bash 中：

```bash
python -m unittest discover -s tests/python -v
```

```bash
bash scripts/build.sh
```

```bash
npx playwright test
```

浏览器测试针对 `public/` 里的真实构建产物，由 `scripts/serve-public.mjs` 提供服务。这个服务器没有热更新，对不存在的地址返回真实的 404 状态码，并套用 `public/_headers` 里的安全响应头，所以测试是在生产用的 CSP 下运行的。

对已部署的站点运行同一套浏览器测试：

```bash
QA_BASE_URL=https://www.invarlab.org npx playwright test
```

## 本地实测结果

- 日期：2026-12-07（本地时间，UTC+8）
- 环境：Windows 11，Git Bash；Hugo 0.171.1，Node.js 26.14.0，Python 3.12.15，Playwright 1.65.2（Chromium），axe-core/playwright 4.14.1
- 代码状态：第 1 到 12 项在提交前测得，当时 `release.json` 中 `commit` 为 `uncommitted`，产物 50 个文件，314,774 字节，目录哈希 `7c100309b620331a27d363d29dee03c2e8f48d33018783736f742cfcde3ba071`
- 提交 `539f57b` 之后重新构建：50 个文件，314,828 字节，目录哈希 `702e9b1b301b1ee0ee4f2a8b5fee6e7c3ad8c57fc04e9f63087cedeb89ee69be`。差别只在 `release.json` 里写入了提交号
- 2026-12-07 域名由 `invarlab.com` 改为 `invarlab.org` 之后重新运行了第 1、3 到 7、11 项：单元测试 44 项通过；`bash scripts/build.sh` 返回 0，50 个文件；浏览器测试 244 项中 241 项通过、3 项按设计跳过。下表“实测”一栏的其余数字仍是改域名之前测得的

| # | 项目 | 命令或方法 | 预期 | 实测 | 状态 |
|---|---|---|---|---|---|
| 1 | 检查脚本单元测试 | `python -m unittest discover -s tests/python` | 全部通过 | 44 项通过 | PASS |
| 2 | Hugo 版本锁定 | `build.sh` 比对 `.hugo-version` | 版本不符时拒绝构建 | 0.171.1 相符 | PASS |
| 3 | 生产构建 | `bash scripts/build.sh` | 返回 0，无警告 | 返回 0。英文 19 页，中文 17 页 | PASS |
| 4 | 外部依赖检查 | `scripts/check-deps.py public` | 无外部渲染依赖 | 30 个 HTML、1 个 CSS、2 个 JS、4 个 SVG，无违规 | PASS |
| 5 | 内部链接与锚点 | `scripts/check-links.py public` | 全部可解析 | 884 处内部引用全部可解析，外链 0 条 | PASS |
| 6 | 内容与 SEO 规则 | `scripts/check-content.py public` | 无问题 | 通过 | PASS |
| 7 | 发布清单 | `scripts/release-manifest.py public` | 写出 `release.json` 和清单 | 已写出，50 个文件 | PASS |
| 8 | 可复现构建 | 把全部源文件复制到空目录后重新构建，比较目录哈希 | 哈希相同 | 两次均为 `7c100309…` | PASS |
| 9 | 预览构建 | `HUGO_ENVIRONMENT=preview bash scripts/build.sh` | 全站 noindex，robots 全禁 | `Disallow: /`，页面带 `noindex, nofollow` | PASS |
| 10 | 数据合规拦截 | 临时加入一条公开的 `under_review` 论文后构建 | 构建失败 | 构建失败并指出该记录。已恢复原文件 | PASS |
| 11 | 浏览器测试全套 | `npx playwright test` | 全部通过 | 244 项中 241 项通过，3 项按设计跳过 | PASS |
| 12 | 测试有效性抽查 | 向首页注入外部图片、低对比度文字、无 alt 图片后运行 | 测试失败 | 两项测试失败并准确指出三处问题。已恢复 | PASS |
| 13 | 全新 Git 检出后构建 | 从 GitHub `git clone` 到临时目录后运行 `bash scripts/build.sh` | 返回 0 | 提交 `539f57b`，返回 0。目录哈希 `702e9b1b…`，与本地工作区的构建相同 | PASS |
| 14 | GitHub Actions 上的 CI | 推送后看 `CI` 工作流 | 通过 | 提交 `539f57b` 的第 1 次运行结论为 success，12 个步骤全部成功，含单元测试、构建与静态检查、浏览器测试。结果取自 GitHub 公开接口，没有读取日志，所以这里不记录 CI 上的测试条数。https://github.com/yudabitrends/invar-lab-site/actions/runs/47706836219 | PASS |
| 15 | 生产发布工作流 | 手动触发 `Deploy (production)` | 两个平台上传成功 | 没有账号、项目和密钥 | BLOCKED |

第 11 项跳过的 3 项：桌面项目跳过“移动端菜单键盘操作”；移动项目跳过“跳转链接焦点顺序”和“桌面导航可见”。它们各自只适用于一种视口。

### 浏览器测试覆盖的内容

两种视口：桌面 1440×900，移动 390×844（触屏，2 倍像素比）。每种视口各运行一遍。

| 内容 | 范围 |
|---|---|
| 页面返回 200，`lang` 正确，恰有一个 `h1`，图片全部加载，无横向溢出 | 28 个页面（14 个路径 × 2 种语言） |
| 没有任何发往其他来源的请求，没有失败请求，没有控制台错误，没有未捕获异常 | 同上 |
| 语言切换往返，落在对应页面 | 14 个路径 |
| 页眉和页脚链接都是根相对路径且返回 200 | 中英文首页 |
| 首页 wordmark、副标题、标语、加入按钮 | 中英文 |
| 中文页面不出现“因瓦”或“待定” | 中文首页 |
| 联系页与加入页没有表单，联系方式状态唯一 | 4 个页面 |
| 不存在的地址返回真实的 404，页面带 noindex，上面的链接可用 | 中英文 |
| `robots.txt`、站点地图、RSS、`release.json` 可访问且内容正确 | 全站 |
| 安全响应头存在，CSP 不含 `unsafe-inline` 和 `unsafe-eval`，未开启 HSTS | 首页 |
| canonical 与 hreflang 指向主域名，页面里没有带域名的链接或资源 | 抽查一页 |
| 跳转链接是第一个焦点，回车后焦点进入主内容 | 桌面 |
| 移动端菜单：回车展开，Tab 进入，Esc 收起并把焦点还给按钮，点击区域不小于 44 像素 | 移动 |
| 明暗主题跟随系统，手动切换后跨页面保持 | 两种视口 |
| 关闭 JavaScript 后内容可读、导航可用 | 两种视口 |
| 首页传输体积预算 | 两种视口 |
| axe-core 扫描，浅色与深色各一遍，移动端另在菜单展开状态下再扫一遍 | 28 个页面加 404 页 |
| 截图 | 首页、研究、加入、研究计划的中英文，另加深色首页 |

### 体积

本地 QA 服务器上实测，未压缩字节数：

| 项目 | 实测 | 目标 |
|---|---|---|
| 首页全部请求合计 | 26,792 字节（4 个请求：HTML、CSS、两个 JS） | 不超过 1 MiB |
| CSS | 14,343 字节 | 测试上限 60 KiB |
| JS | 1,228 字节 | 测试上限 20 KiB |
| 最大的图片 | `og.png` 35,444 字节，`wordmark-preview.png` 45,382 字节 | 单张不超过 300 KiB |

首页本身不加载任何图片，wordmark 是 HTML 文字。favicon 没有计入上表。

### 证据位置

| 证据 | 位置 | 是否入库 |
|---|---|---|
| 截图 18 张 | `reports/screenshots/` | 否，CI 中作为产物保存 |
| 首页体积明细 | `reports/logs/home-budget-*.json` | 否 |
| Playwright HTML 报告 | `playwright-report/` | 否 |
| 文件清单与哈希 | `build/release-manifest.json` | 否 |
| 本次验收报告 | `reports/release-local-2026-12-07.md` | 是 |

## 人工复核

| 项目 | 做了什么 | 状态 |
|---|---|---|
| 截图目检 | 看了桌面英文首页、深色首页、桌面中文研究页、移动中文首页、移动英文加入页。发现并修掉一处问题：桌面端首页的装饰线条压住了 wordmark | PASS（限于这 5 张） |
| 其余 13 张截图 | 没有逐张看 | NOT RUN |
| 读屏软件实测（NVDA、VoiceOver 等） | 没有做 | NOT RUN |
| 200% 与 400% 缩放 | 没有做 | NOT RUN |
| 真实手机上的触摸操作 | 没有做 | NOT RUN |
| Firefox、Safari（WebKit） | 没有做，只测了 Chromium | NOT RUN |
| 中文排版细读（换行、标点） | 只在截图里粗看 | NOT RUN |

**自动扫描没有发现问题，不等于网站符合 WCAG 2.2 AA。** axe-core 只能发现一部分可访问性问题。上表里 NOT RUN 的项目完成之前，不能对外声称符合该标准。

## 上线后才能做的验收

以下各项都需要真实域名。目前全部是 BLOCKED。

| 项目 | 方法 | 标准 |
|---|---|---|
| 两个域名 HTTPS 有效 | `python scripts/check-certs.py www.invarlab.org cn.invarlab.org` | 证书有效且与主机名匹配 |
| 两边内容一致 | `python scripts/verify-live.py --manifest … --host … --host …` | 两边 `release.json` 的 commit 相同，文件哈希与构建一致。若平台改写了 HTML，要在报告里说明 |
| 线上无第三方请求 | `QA_BASE_URL=https://… npx playwright test` | 与本地相同的测试全部通过。重点看托管平台有没有注入脚本 |
| 真实 404 | 上一条已包含 | 返回 404，不是 200 |
| 大陆可达性 | ITDOG、BOCE 等多地探针，尽量覆盖北京、上海、广州的电信、联通、移动 | 记录每个探针的结果，包括超时和失败。不能用海外代理代替 |
| 海外可达性 | WebPageTest 等，至少美国和欧洲 | 同上 |
| 性能 | 无缓存、移动网络条件 | 大陆首页完全加载 3 秒内，海外 2 秒内。同时记录 TTFB、LCP、总传输量、p50 和 p95，样本不足时注明 |
| 根域跳转 | `curl -I https://invarlab.org/research/?a=1` | 301 或 308 到 `https://www.invarlab.org/research/?a=1` |

每条结果都要写明日期、工具、探针地区、运营商、测试地址、HTTP 与 TLS 状态。第三方测速的单次结果不是服务承诺。大陆真实网络的测试需要站长协助。
