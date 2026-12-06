# INVAR Lab 官网

INVAR Lab 的双语静态网站源码：英文在 `/`，中文在 `/zh/`。用 Hugo 生成纯静态 HTML/CSS 和少量 JS，没有数据库、后端、登录、表单或第三方脚本。

当前状态见 [IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md)，站长待办见 [OWNER_CHECKLIST.md](OWNER_CHECKLIST.md)，尚未解决的问题见 [KNOWN_ISSUES.md](KNOWN_ISSUES.md)。

## 工具版本（已锁定）

| 工具 | 版本 | 锁定位置 | 用途 |
|---|---|---|---|
| Hugo | 0.171.1（标准版） | `.hugo-version`、`scripts/hugo-checksums.txt` | 生成站点 |
| Node.js | 26.14.0 LTS | `.nvmrc` | 只用于浏览器测试和部署 CLI |
| Python | 3.12（≥ 3.10 即可） | `.python-version` | 检查脚本，只用标准库 |
| Playwright | 1.65.2 | `package-lock.json` | 浏览器测试 |
| axe-core/playwright | 4.14.1 | `package-lock.json` | 可访问性扫描 |
| wrangler | 4.171.0 | `tools/deploy/package-lock.json` | 上传 Cloudflare Pages |
| edgeone | 1.7.8 | `tools/deploy/package-lock.json` | 上传 EdgeOne Pages |

Hugo 自 v0.170.0 起不再区分 extended 版，标准版已包含原 extended 版的 WebP 编码功能。

## 安装（Windows）

```powershell
winget install --id Hugo.Hugo.Extended -e --version 0.171.1
```

```powershell
winget install --id OpenJS.NodeJS.LTS -e --version 26.14.0
```

```powershell
winget install --id Python.Python.3.12 -e
```

装完后重开终端，在仓库根目录安装测试依赖：

```powershell
npm ci
```

```powershell
npx playwright install chromium
```

构建脚本是 Bash 脚本，在 Windows 上用 Git Bash 运行。如果 `python3` 或 `python` 不在 PATH 中，用环境变量 `PYTHON` 指定解释器路径。

## 日常命令

以下命令都在仓库根目录、Git Bash 中运行。

| 目的 | 命令 |
|---|---|
| 本地预览（热更新，开发用） | `hugo server` |
| 生产构建并做全部静态检查 | `bash scripts/build.sh` |
| 预览构建（noindex，robots 全禁） | `HUGO_ENVIRONMENT=preview bash scripts/build.sh` |
| 检查脚本的单元测试 | `python -m unittest discover -s tests/python -v` |
| 浏览器测试（针对 `public/` 真实产物） | `npx playwright test` |
| 只服务 `public/`（真实 404 状态码） | `node scripts/serve-public.mjs --port 4173` |
| 重新渲染 OG 图、favicon 等位图 | `node scripts/render-brand.mjs` |

`hugo server` 用开发环境，页面带 `noindex`。验收只认 `bash scripts/build.sh` 加 `npx playwright test` 的结果。

`scripts/build.sh` 依次执行：校验 Hugo 版本 → Hugo 构建（任何警告都视为失败）→ 写 `public/release.json` 和 `build/release-manifest.json` → 外部依赖检查 → 内部链接检查 → 内容与 SEO 检查。任何一步失败都返回非零。

## 目录结构

```text
invar-lab-site/
├── hugo.yaml                 站点配置（语言、菜单、baseURL）
├── data/
│   ├── lab.yaml              品牌与身份的唯一配置源
│   ├── research.yaml         方法论基础、基本问题、应用方向
│   ├── programs.yaml         研究计划及状态
│   ├── people.yaml           已审核的公开成员
│   ├── publications.yaml     论文记录（中英文共用一份）
│   ├── projects.yaml         公开项目
│   └── resources.yaml        公开资源
├── i18n/{en,zh}.yaml         界面文字
├── content/{en,zh}/          页面正文（Markdown）
├── layouts/                  自定义主题模板
├── assets/{css,js}/          样式与脚本（构建时压缩并加指纹）
├── static/                   原样发布的文件（wordmark、favicon、OG 图、_headers、edgeone.json）
├── scripts/                  构建、检查、发布与运维脚本
├── tests/{python,e2e}/       单元测试与浏览器测试
├── tools/deploy/             锁定版本的部署 CLI（只在发布工作流中安装）
├── .github/workflows/        ci.yml、deploy.yml
├── docs/                     部署、DNS/TLS、内容、QA、品牌、运维文档
└── reports/                  验收报告（截图与日志不入库）
```

`public/`、`build/`、`node_modules/`、测试输出和任何 `.env*` 文件都不入库。

## 修改内容

详细规则见 [docs/CONTENT_GUIDE.md](docs/CONTENT_GUIDE.md)。

**改品牌信息、邮箱等：** 只改 `data/lab.yaml`。值为 `null` 的字段在页面上完全不显示。

**添加成员：** 在 `data/people.yaml` 加一条记录。必须得到本人同意并核实信息后，才能把 `public` 设为 `true`。

**添加论文：** 在 `data/publications.yaml` 加一条记录。中英文页面共用这一条，不要复制两份。`under_review` 状态的记录不能公开，构建会直接失败。

**添加新闻：** 在 `content/en/news/` 和 `content/zh/news/` 各建一个同名 `.md` 文件，写明 `title`、`description`、`date`。日期在未来的文章不会发布。

**添加研究计划详情页：** 在 `data/programs.yaml` 把该计划的 `has_page` 设为 `true`，并在两种语言的 `content/*/programs/` 下各建 `<id>.md`。

改完后运行 `bash scripts/build.sh` 和 `npx playwright test`，通过后再提 PR。

## 部署

站点一次构建，同一份 `public/` 上传到 Cloudflare Pages（国际线）和 EdgeOne Pages（面向国内的线路）。发布只能在 GitHub Actions 里手动触发 `Deploy (production)` 工作流，并输入 `DEPLOY` 确认。

账号、域名、密钥都由站长本人操作，步骤见 [OWNER_CHECKLIST.md](OWNER_CHECKLIST.md) 和 [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)。DNS 与证书见 [docs/DNS-TLS.md](docs/DNS-TLS.md)。

本仓库不含任何密钥。密钥只存放在 GitHub 的 `production` 环境里。
