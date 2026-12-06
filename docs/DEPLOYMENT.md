# 部署说明

本文说明站点怎样发布到 Cloudflare Pages 和 EdgeOne Pages。标 **[站长]** 的步骤只能由站长本人完成，标 **[Claude]** 的步骤可以交给 Claude Code。

截至 2026-12-07，尚未进行过任何真实部署。本文里的控制台菜单名称来自官方文档，可能与你看到的界面有出入，以实际界面为准。发现不一致时记到 `KNOWN_ISSUES.md`。

## 架构

```text
GitHub (invar-lab-site, main)
  └─ GitHub Actions「Deploy (production)」
       build 任务：检出 → Hugo 构建一次 → 全部 QA → 产物 release-<sha>
       deploy 任务：下载同一产物 → 校验哈希 → 上传两家平台 → 校验线上
            ├─ Cloudflare Pages（Direct Upload）  → www.invarlab.com
            └─ EdgeOne Pages（Direct Upload）     → cn.invarlab.com
```

两家平台拿到的是同一次构建的同一份 `public/`。对访客可见的内容完全一致。`_headers` 和 `edgeone.json` 是纯托管配置，分别由两家平台读取。

## 发布前提

| 条件 | 由谁完成 | 状态 |
|---|---|---|
| 代码推送到 GitHub 的 `main` 分支 | 站长确认后推送 | 未做 |
| Cloudflare Pages 的 Direct Upload 项目 | 站长 | 未做 |
| EdgeOne Pages 的直接上传项目 | 站长 | 未做 |
| GitHub `production` 环境及其密钥、变量 | 站长 | 未做 |
| 至少一次人工确认成功的发布演练 | 站长与 Claude | 未做 |

## 一、创建两个平台项目 [站长]

### Cloudflare Pages

1. 登录 Cloudflare 控制台，进入 Workers & Pages，新建 Pages 项目。
2. 创建方式选 **Direct Upload**（直接上传）。不要选连接 Git。这两种项目类型创建后不能互相转换。
3. 项目名自定，记下来。它会决定预览地址 `<项目名>.pages.dev`。
4. 创建时如果要求先上传一次文件，可以上传任意一个占位 HTML，之后会被正式发布覆盖。
5. 创建 API Token：My Profile → API Tokens → Create Token → 自定义，权限只给 **Account / Cloudflare Pages / Edit**。
6. 记下 Account ID（在账号概览页）。

Cloudflare 官方文档现在对新项目也推荐 Workers Static Assets。如果控制台不再提供 Pages 的 Direct Upload 入口，先停下，把情况告诉 Claude，不要自行改用别的产品。

### EdgeOne Pages

1. 登录 EdgeOne Pages 控制台，新建项目，类型选**直接上传**。
2. 加速区域选**全球可用区（不含中国大陆）**。没有 ICP 备案时不能选包含中国大陆的区域。
3. 记下项目名。
4. 在控制台生成用于 CI/CD 的 API Token。

注意：CLI 的 `-n` 参数在项目不存在时会新建一个项目。项目名写错不会报错，而是悄悄建出一个新项目。录入变量时请核对拼写。

## 二、在 GitHub 录入密钥和变量 [站长]

仓库 → Settings → Environments → 新建名为 `production` 的环境。建议给它加上 Required reviewers（审批人填你自己）并限制只允许 `main` 分支部署。

在这个环境里添加：

| 名称 | 类型 | 值 |
|---|---|---|
| `CLOUDFLARE_API_TOKEN` | Secret | Cloudflare API Token |
| `CLOUDFLARE_ACCOUNT_ID` | Secret | Cloudflare Account ID |
| `EDGEONE_API_TOKEN` | Secret | EdgeOne Pages API Token |
| `CLOUDFLARE_PROJECT` | Variable | Cloudflare Pages 项目名 |
| `EDGEONE_PROJECT` | Variable | EdgeOne Pages 项目名 |
| `PRIMARY_HOST` | Variable | `www.invarlab.com`，绑定域名并通过 HTTPS 验证后再填 |
| `CN_HOST` | Variable | `cn.invarlab.com`，同上 |

密钥只在这里录入。不要发给 Claude，不要写进任何文件、聊天或截图。

`PRIMARY_HOST` 和 `CN_HOST` 留空时，发布后的线上校验会跳过并标为 NOT RUN。域名还没绑定时就应该留空。

## 三、发布 [站长触发]

1. 确认要发布的提交已经在 `main` 上，并且该提交的 CI 通过。
2. GitHub → Actions → Deploy (production) → Run workflow。
3. `confirm` 填 `DEPLOY`，`target` 保持 `both`。
4. 如果环境设了审批，在 deploy 任务处点批准。
5. 等工作流结束，看运行摘要。

工作流做了什么：

- **build 任务**：只构建一次，跑完单元测试、静态检查、浏览器测试，把 `public/` 和哈希清单存为产物 `release-<sha>`，保留 90 天。
- **deploy 任务**：下载这份产物，逐文件校验 SHA-256，确认是干净提交的构建，检查密钥和变量是否齐全，然后依次上传 Cloudflare 和 EdgeOne，最后从线上逐文件取回并与清单比对。

实际执行的上传命令（CLI 版本已锁定，参数已对照 CLI 的帮助输出核对）：

```bash
npx --no-install wrangler pages deploy ../../public \
  --project-name "$CLOUDFLARE_PROJECT" --branch main \
  --commit-hash "$GITHUB_SHA" --commit-message "release $GITHUB_SHA" --commit-dirty=false
```

```bash
npx --no-install edgeone makers deploy ../../public \
  -n "$EDGEONE_PROJECT" -t "$EDGEONE_API_TOKEN" -e production -a overseas
```

关于 EdgeOne 命令的两点说明：

- CLI 1.7.x 把 `edgeone pages` 改名为 `edgeone makers`，旧名仍等价。
- `-a` 的默认值是 `global`，包含中国大陆节点。工作流写死了 `-a overseas`。备案完成之前不要改它。

### 首次发布是演练

第一次运行时域名还没绑定，`PRIMARY_HOST` 和 `CN_HOST` 为空。这次发布只把文件传到两家平台的默认地址。请做以下检查并把结果告诉 Claude：

1. 打开 Cloudflare 给出的 `*.pages.dev` 地址，确认首页、中文页、任意一个不存在的地址（应显示 404 页）都正常。
2. 打开 EdgeOne 控制台给出的预览地址做同样的检查。从大陆访问 EdgeOne 的平台默认域名可能返回 401，这是未备案时的已知行为，不代表正式域名不可用。
3. 两边都访问 `/release.json`，确认 `commit` 相同。
4. 在 EdgeOne 控制台确认这次部署没有触发平台自己的构建，文件数量与产物一致（当前为 50 个文件）。
5. 检查响应头里有没有 `Content-Security-Policy`。EdgeOne 是否读取直接上传目录里的 `edgeone.json`，官方文档没有写明，需要这一步实测。

演练通过后再绑定域名，见 `docs/DNS-TLS.md`。

## 四、没有密钥时的状态

没有录入密钥时，CI 工作流照常运行并通过，生产发布工作流在检查配置这一步失败，并报出缺少哪些配置。这时什么都不会上传。状态记为 BLOCKED。

## 五、失败与回滚

两家平台的发布不是原子操作。可能出现一边成功、一边失败。

| 情况 | 现象 | 处理 |
|---|---|---|
| Cloudflare 上传失败 | 工作流在该步骤停止，EdgeOne 没有执行 | 两边都还是旧版本。排查后重新运行整个工作流 |
| Cloudflare 成功，EdgeOne 失败 | 工作流失败，两边版本不一致 | 对同一个提交重新运行，`target` 选 `edgeone` |
| 两边上传成功，线上校验失败 | 工作流失败，摘要写明哪台主机不一致 | 看校验报告产物。若只是 CDN 尚未刷新，稍后只重跑校验即可。若内容确实不同，按下面回滚 |
| 新版本有问题需要撤回 | — | 见下 |

回滚到上一个版本：

1. **重新发布旧提交（首选）**：在 `main` 上 revert 有问题的提交，CI 通过后正常发布。两边同时回到一致的内容。
2. **平台内回滚**：Cloudflare Pages 控制台的 Deployments 列表里可以把旧部署重新设为生产版本。EdgeOne 控制台如有同类功能可同样操作。两边要回到同一个提交，回滚后访问两边的 `/release.json` 核对。
3. **重传旧产物**：90 天内的 `release-<sha>` 产物可以下载后用上面的命令手工重传。这一步需要密钥，只能由站长操作。

任何时候都不要因为一边发布失败去改 DNS。DNS 变更只在 `docs/DNS-TLS.md` 描述的情形下由站长执行。

## 六、开启自动发布（暂不启用）

目前只能手动触发。等至少一次演练和一次正式发布都由站长确认成功后，可以考虑给 `deploy.yml` 加上 `push: branches: [main]` 触发。那时 `confirm` 输入需要相应调整，并且必须保留 `production` 环境的审批。这个改动要站长明确同意。
