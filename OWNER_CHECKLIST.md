# 站长待办清单

这些事只能由 Yuda Bi 本人完成。按顺序做。每一步做完后，只需要把“回复给 Claude”一栏里的**公开信息**告诉 Claude。

**不要把密码、Token、私钥、验证码、身份证信息发给 Claude，也不要写进任何文件。**

费用一栏写“未确认”的，表示我没有查到你账户下的实际报价，以你在控制台看到的为准。

## A. 现在就可以做（不需要任何账号）

| # | 做什么 | 回复给 Claude |
|---|---|---|
| A1 | 看本地站点。在 `invar-lab-site` 目录运行 `hugo server`，打开终端里显示的本地地址 | 哪里要改 |
| A2 | 按 `docs/CONTENT_REVIEW.md` 逐条审核文字，共 17 项 | 每项的结论或修改意见 |
| A3 | 审核 wordmark（`static/img/wordmark-preview.png`）。它现在用系统字体，不同电脑上字形不同 | 接受临时稿，还是要指定字体 |
| A4 | 确认 ICA 研究计划的状态：已有真实进行中的工作就是 Active，否则保持 Proposed | Active 或 Proposed |
| A5 | 决定是否发布成立公告（动态页现有一条“INVAR Lab 成立”） | 保留或删除 |
| A6 | 决定公开联系方式：邮箱、GitHub 用户名或组织名、个人主页。都可以暂时不给 | 确认可公开的值，或“暂不公开” |
| A7 | 决定是否现在提交代码。如果要，告诉 Claude 提交时用的 Git 用户名和邮箱 | 是否提交；用户名和邮箱 |

## B. 账号（费用：免费）

| # | 做什么 | 具体位置 | 回复给 Claude |
|---|---|---|---|
| B1 | 准备 GitHub 账号，开启两步验证，保存恢复码 | github.com → Settings → Password and authentication | 用户名或组织名 |
| B2 | 新建仓库 `invar-lab-site`，不要勾选自动生成 README。已完成：`yudabitrends/invar-lab-site`，公开 | github.com → New repository | 仓库地址 |
| B3 | 注册 Cloudflare 账号，开启两步验证。账号已注册；两步验证是否开启未确认 | dash.cloudflare.com | 已完成 |
| B4 | 注册腾讯云账号并完成实名认证，开启两步验证 | cloud.tencent.com | 已完成 |

站长 2026-12-07 决定仓库公开。原因：GitHub 免费账号只能在公开仓库里使用 `production` 环境（E3 到 E5）。若以后改回私有，先看 `KNOWN_ISSUES.md` 第 13 项。

## C. 域名（费用：站长已支付，金额未告知 Claude；续费价格以 Cloudflare 报价为准）

| # | 做什么 | 具体位置 | 回复给 Claude |
|---|---|---|---|
| C1 | 选定并注册域名。已完成：站长在 Cloudflare Registrar 注册了 `invarlab.org`（2026-12-07 告知 Claude） | Cloudflare 控制台 → Domain Registration | 选定的域名 |
| C2 | 确认域名的 DNS 由 Cloudflare 托管。已完成：公共 DNS 查询到的 NS 是 `dawn.ns.cloudflare.com` 和 `ricardo.ns.cloudflare.com` | Cloudflare 控制台 → 域名 → DNS | 已生效 |
| C3 | 开启域名自动续费，确认注册邮箱能收到邮件 | Cloudflare 控制台 → Domain Registration → Manage | 已确认 |
| C4 | 每次改动 DNS 之前，导出当前全部记录并保存 | 域名 → DNS → Records → Import and Export | 已保存 |

任务书原定在腾讯云注册 `invarlab.com` 并由 DNSPod 托管 DNS。现在域名和 DNS 都在 Cloudflare，后果见 `docs/DNS-TLS.md` 的“基本安排”。

在 Cloudflare Registrar 注册的域名只能使用 Cloudflare 的域名服务器，不能改到 DNSPod。

## D. 两个托管项目（费用：免费额度内；额度上限未确认）

详细步骤见 `docs/DEPLOYMENT.md` 第一节。

| # | 做什么 | 具体位置 | 回复给 Claude |
|---|---|---|---|
| D1 | 新建 Cloudflare Pages 项目，类型选 **Direct Upload** | Cloudflare 控制台 → Workers & Pages → Create → Pages | 项目名；给出的 `*.pages.dev` 地址 |
| D2 | 创建 API Token，权限只选 Account / Cloudflare Pages / Edit | My Profile → API Tokens → Create Token | 已创建（不要发 Token） |
| D3 | 找到 Account ID | 账号概览页 | 已找到（不要发） |
| D4 | 新建 EdgeOne Pages 项目，类型选**直接上传**，区域选**全球可用区（不含中国大陆）** | EdgeOne Pages 控制台 → 新建项目 | 项目名；所选区域 |
| D5 | 生成 EdgeOne Pages 的 API Token | EdgeOne Pages 控制台的 API Token 页面 | 已创建（不要发 Token） |
| D6 | 查看两家的免费额度：流量、请求数、文件数、部署次数 | 各自的套餐或用量页面 | 有没有需要注意的上限 |

D1 如果找不到 Direct Upload 入口，先停下告诉 Claude。D4 没有备案时一定不要选包含中国大陆的区域。

## E. 推送代码并录入密钥（费用：免费额度内）

| # | 做什么 | 具体位置 | 回复给 Claude |
|---|---|---|---|
| E1 | 确认可以把代码推送到 B2 的仓库。已完成 | — | 同意推送 |
| E2 | 推送后查看 CI 是否通过 | 仓库 → Actions → CI | 通过或失败 |
| E3 | 新建环境 `production`，加上审批人（你自己），限制只允许 `main` | 仓库 → Settings → Environments | 已建立 |
| E4 | 在 `production` 环境里添加 3 个 Secret：`CLOUDFLARE_API_TOKEN`、`CLOUDFLARE_ACCOUNT_ID`、`EDGEONE_API_TOKEN` | 同上 → Environment secrets | 已添加 |
| E5 | 在同一环境里添加 2 个 Variable：`CLOUDFLARE_PROJECT`、`EDGEONE_PROJECT` | 同上 → Environment variables | 已添加 |

`PRIMARY_HOST` 和 `CN_HOST` 这两个变量先不要加，等 G 部分做完再加。

## F. 首次发布演练

| # | 做什么 | 具体位置 | 回复给 Claude |
|---|---|---|---|
| F1 | 手动触发发布：`confirm` 填 `DEPLOY`，`target` 选 `both` | 仓库 → Actions → Deploy (production) → Run workflow | 运行结果 |
| F2 | 批准 deploy 任务 | 该次运行的页面 | — |
| F3 | 打开两个平台的预览地址，检查首页、中文页、一个不存在的地址 | 浏览器 | 是否正常 |
| F4 | 两边都打开 `/release.json`，看 `commit` 是否相同 | 浏览器 | 是否相同 |
| F5 | 在 EdgeOne 控制台确认这次部署没有触发平台构建，文件数为 50 | EdgeOne 控制台 → 部署记录 | 是否一致 |

从大陆访问 EdgeOne 的平台默认域名可能返回 401。这是未备案时的已知行为。

## G. 绑定域名

详细步骤见 `docs/DNS-TLS.md`。

| # | 做什么 | 具体位置 | 回复给 Claude |
|---|---|---|---|
| G1 | 在 Cloudflare Pages 项目里添加自定义域名 `www.invarlab.org` | 项目 → Custom domains → Set up a custom domain | 页面显示的状态 |
| G2 | 按页面提示确认 DNS 记录。域名在同一个 Cloudflare 账号下，CNAME 由 Cloudflare 自动添加，不要自己手动加 | 同上 | 已激活 |
| G3 | 在 EdgeOne Pages 项目里添加自定义域名 `cn.invarlab.org` | 项目 → 域名管理 | 控制台给出的 CNAME 目标和验证记录 |
| G4 | 在 Cloudflare DNS 添加 `cn` 的 CNAME 和控制台要求的验证记录，代理状态选 **DNS only**（灰色云朵） | 域名 → DNS → Records | 已添加 |
| G5 | 等两边证书签发，浏览器打开两个 `https://` 地址确认 | 浏览器 | 是否正常 |
| G6 | 在 `production` 环境里添加变量 `PRIMARY_HOST` 和 `CN_HOST` | 同 E5 | 已添加 |
| G7 | 用大陆的网络测试 `https://cn.invarlab.org/`，最好换几个运营商 | 手机流量、家庭宽带，或 ITDOG、BOCE | 各网络下的结果 |

G 部分通过后，告诉 Claude 开启页脚的“中国大陆访问入口”链接，然后做一次正式发布。

## H. 以后再说

| 事项 | 说明 |
|---|---|
| 根域 `invarlab.org` 跳转到 `www` | 用 Cloudflare 的 Bulk Redirects，步骤见 `docs/DNS-TLS.md`。`www` 生效后再做 |
| 同一域名分线路 | 可选，高风险，需要单独批准。DNS 在 Cloudflare 时原方案不能直接执行 |
| 邮箱 | 本次不要求。配置前先确认 MX、SPF、DKIM、DMARC |
| 向搜索引擎提交站点地图 | 正式上线并确认内容后 |
| ICP 备案 | 需要先确认与团队真实性质相符的备案主体，以及在 Cloudflare 注册的域名能否备案 |
| 证书到期自动提醒 | 需要你同意后添加一个定时工作流 |
