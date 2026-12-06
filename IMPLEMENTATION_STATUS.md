# 实施状态

最近更新：2026-12-07（本地时间，UTC+8）

**当前级别：`LOCAL_READY`。** 本地开发和验收完成。代码已推送到 GitHub 公开仓库 `yudabitrends/invar-lab-site`，CI 首次运行通过。没有做过任何部署，没有任何线上地址。

状态含义：PASS 实测通过；FAIL 实测失败；BLOCKED 缺少外部条件；NOT RUN 没有执行。

## 阶段总览

| 阶段 | 内容 | 状态 | 说明 |
|---|---|---|---|
| P0 | 本地初始化 | PASS | 工具已安装并锁定版本，仓库结构建好 |
| P1 | 品牌与内容 | PASS（待站长审核） | 页面、数据、wordmark 完成。内容需站长按 `docs/CONTENT_REVIEW.md` 确认 |
| P2 | 构建与 QA | PASS | 构建、检查脚本、浏览器测试全部通过。GitHub 上的 CI 首次运行通过 |
| P3 | 账号与发布准备 | 进行中 | GitHub 仓库已建并推送。当前只走 GitHub 加 Cloudflare 的路线。域名 `invarlab.org` 已注册。Cloudflare Pages 项目、域名绑定和密钥待站长操作。腾讯云暂缓 |
| P4 | 双入口上线 | BLOCKED | 依赖 P3 |
| P5 | 共享域名（可选） | NOT RUN | 依赖 P4，且需站长单独批准 |
| P6 | 长期维护 | 部分完成 | 文档和无密钥诊断脚本已写好。线上检查要等上线后 |

## P0 本地初始化

| 项目 | 状态 | 命令或证据 | 结果 |
|---|---|---|---|
| 检查工作目录 | PASS | 列目录 | 原有任务书和一张 PNG，没有已有站点。新建 `invar-lab-site/`，原文件未动 |
| 安装 Hugo | PASS | `winget install Hugo.Hugo.Extended --version 0.171.1` | `hugo v0.171.1` |
| 安装 Node.js | PASS | `winget install OpenJS.NodeJS.LTS --version 26.14.0` | `v26.14.0`，npm 11.21.3 |
| Python | PASS | 使用本机已有的 uv 管理的解释器 | 3.12.15。它不在 PATH 中，见 `KNOWN_ISSUES.md` |
| 初始化仓库 | PASS | `git init -b main`，`git push -u origin main` | 首次提交 `539f57b` 已推送。作者邮箱用 GitHub 的 noreply 地址，只在本仓库内配置 |
| 版本锁定文件 | PASS | `.hugo-version`、`.nvmrc`、`.python-version`、两个 `package-lock.json`、`scripts/hugo-checksums.txt` | 已建立 |

### 与任务书不一致之处

| 任务书的说法 | 实际情况 | 处理 |
|---|---|---|
| 使用 Hugo extended 版 | Hugo 从 v0.170.0 起取消了 extended 版，标准版已含 WebP 编码（官方安装文档） | 锁定标准版 0.171.1。本站只用纯 CSS，不受影响 |
| `edgeone pages deploy … -e production` | CLI 1.7.8 把命令改名为 `edgeone makers deploy`，旧名等价。另有 `-a` 区域参数，默认 `global`（含中国大陆） | 工作流用新命令，并写死 `-a overseas` |
| 数据文件列出 `projects.yaml` | 研究计划和资源也需要结构化数据 | 增加了 `programs.yaml` 和 `resources.yaml` |
| 用 `.Site.Data`、`.Site.Sites` 的常见写法 | Hugo 0.156 起已移除，改为 `hugo.Data`、`hugo.Sites` | 模板使用新写法 |
| 默认会生成 `/en/` 跳转页 | 该页用带主域名的 meta refresh，会把镜像访客带到国际站 | 配置 `disableDefaultLanguageRedirect: true`，不生成该页 |

## P1 品牌与内容

| 项目 | 状态 | 证据 | 说明 |
|---|---|---|---|
| 唯一配置源 | PASS | `data/lab.yaml` | 模板全部从这里读 |
| Wordmark SVG（浅、深、单色） | PASS（临时稿） | `static/img/wordmark*.svg` | 用系统衬线字体，待站长审核。见 `docs/BRAND.md` |
| favicon、OG 图、预览图 | PASS | `node scripts/render-brand.mjs` | 已生成并目检 OG 图 |
| 13 类页面的中英文版本 | PASS | `scripts/check-content.py` | 12 个必备路径和 404 页在两种语言下都存在 |
| 双语导航、页脚、语言切换 | PASS | 浏览器测试 | 14 个路径往返切换通过 |
| 数据结构与合规校验 | PASS | `layouts/_partials/validate-data.html` | 违规时构建失败，已用反例验证 |
| 不发布未确认信息 | PASS | 内容检查与浏览器测试 | 邮箱、中文名、成员细节、论文都为空，页面不显示占位文字 |
| 内容审核清单 | PASS | `docs/CONTENT_REVIEW.md` | 17 项待站长确认 |
| 站长审核内容 | NOT RUN | — | 等站长 |

## P2 构建与 QA

详细结果见 `docs/QA.md`。

| 项目 | 状态 | 命令 | 结果摘要 |
|---|---|---|---|
| 单元测试 | PASS | `python -m unittest discover -s tests/python` | 44 项通过 |
| 构建与静态检查 | PASS | `bash scripts/build.sh` | 返回 0。50 个文件，314,828 字节（提交后） |
| 外部依赖 | PASS | `scripts/check-deps.py public` | 无违规 |
| 内部链接 | PASS | `scripts/check-links.py public` | 884 处引用全部可解析 |
| 内容与 SEO | PASS | `scripts/check-content.py public` | 通过 |
| 可复现 | PASS | 干净目录重建后比较哈希 | 相同 |
| 浏览器测试 | PASS | `npx playwright test` | 241 通过，3 按设计跳过 |
| axe 自动扫描 | PASS | 含在上一项 | 浅色与深色下均无违规。这不等于符合 WCAG |
| 截图 | PASS | `reports/screenshots/` | 18 张，目检了其中 5 张 |
| 首页体积 | PASS | `reports/logs/home-budget-*.json` | 26,792 字节（未压缩） |
| 全新 `git clone` 后构建 | PASS | 从 GitHub 克隆到临时目录后 `bash scripts/build.sh` | 返回 0，目录哈希与本地工作区构建相同 |
| GitHub Actions CI | PASS | 推送 `539f57b` 触发，第 1 次运行 | 结论 success，12 个步骤全部成功，用时约 2 分钟。https://github.com/yudabitrends/invar-lab-site/actions/runs/47706836219 |
| Firefox、WebKit | NOT RUN | — | 只测了 Chromium |
| 读屏、缩放、真机 | NOT RUN | — | 需人工 |

## P3 账号与发布准备

| 项目 | 状态 | 说明 |
|---|---|---|
| `ci.yml` | PASS | 只读权限，不含密钥，action 固定到 commit SHA。已在 GitHub 上运行通过 |
| `deploy.yml` | PASS（未在 GitHub 运行） | 仅手动触发，需输入 DEPLOY，只允许 `main`，一次构建，校验哈希后上传两处 |
| 部署 CLI 锁定 | PASS | `tools/deploy/package-lock.json`。两个 CLI 的参数已对照帮助输出核对 |
| 安全响应头配置 | PASS（本地） | `static/_headers`、`static/edgeone.json`。本地测试在同一 CSP 下通过。平台上是否生效未验证 |
| 站长操作说明 | PASS | `OWNER_CHECKLIST.md`、`docs/DEPLOYMENT.md`、`docs/DNS-TLS.md` |
| GitHub 账号与仓库 | PASS | `yudabitrends/invar-lab-site`，公开。公开是站长 2026-12-07 的决定，原因见 `KNOWN_ISSUES.md` 第 9、13 项 |
| 域名 | PASS | 站长在 Cloudflare Registrar 注册了 `invarlab.org`（2026-12-07 告知 Claude）。用 `nslookup -type=NS invarlab.org 1.1.1.1` 查到 NS 为 Cloudflare。`www` 和根域还没有解析记录 |
| Cloudflare 账号与 Pages 项目 | BLOCKED | 站长。下一步 |
| 腾讯云账号与 EdgeOne Pages 项目 | BLOCKED | 站长。暂缓 |
| GitHub `production` 环境的密钥与变量 | BLOCKED | 站长 |
| 首次发布演练 | BLOCKED | 依赖以上各项 |

## P4 双入口上线

全部 BLOCKED，依赖 P3。待办：绑定 `www` 和 `cn`、添加 DNS、验证 HTTPS、比对两边版本、多地区探针、性能测量。标准见 `docs/QA.md` 末节。

## P5 共享域名

NOT RUN。可选项，高风险。预演步骤和回退方案见 `docs/DNS-TLS.md`。

## P6 长期维护

| 项目 | 状态 | 说明 |
|---|---|---|
| 运维文档 | PASS | `docs/OPERATIONS.md` |
| 证书检查脚本 | PASS（未对真实域名运行） | `scripts/check-certs.py` |
| 线上一致性脚本 | PASS（未对真实域名运行） | `scripts/verify-live.py` |
| 定期提醒工作流 | NOT RUN | 未创建，需站长同意 |
| 备份 | NOT RUN | 上线后按 `docs/OPERATIONS.md` 执行 |

## 下一步

1. 站长新建 Cloudflare Pages 项目（Direct Upload），见 `OWNER_CHECKLIST.md` D1。
2. 站长在项目里绑定 `www.invarlab.org`（G1、G2），Claude 验证 HTTPS 和内容。
3. 站长创建 API Token、找到 Account ID（D2、D3），在 GitHub 新建 `production` 环境并录入 Cloudflare 的两个 Secret 和一个 Variable（E3 到 E5 中 Cloudflare 的部分）。
4. 站长手动触发 `Deploy (production)`，`target` 选 `cloudflare`，做首次经工作流的发布。
5. 配置根域到 `www` 的跳转。
6. 站长审核内容和 wordmark（`docs/CONTENT_REVIEW.md`）。
7. 腾讯云和 EdgeOne 之后再做。
