# 运维手册

站点上线后的日常维护。上线之前，本文里涉及线上主机的检查都还不能执行。

## 例行检查

| 频率 | 做什么 | 怎么做 |
|---|---|---|
| 每周 | 两个入口都能打开，版本一致 | 浏览器打开两个域名，再比较两边的 `/release.json` |
| 每月 | 证书剩余有效期 | `python scripts/check-certs.py www.invarlab.com cn.invarlab.com` |
| 每月 | 两个平台控制台里的域名绑定状态 | 站长登录控制台查看。共享域名模式下尤其重要 |
| 每月 | 域名到期日和续费状态 | 站长在注册商处查看 |
| 每季度 | 备份仓库和最近一次发布的产物 | 见下文“备份” |
| 每季度 | 复核工具版本和依赖 | 见下文“更新工具版本” |
| 每季度 | 复核公开内容 | 对照 `docs/CONTENT_REVIEW.md`，更新 `programs.yaml` 的 `last_reviewed` |

比较两边版本：

```bash
curl -fsS https://www.invarlab.com/release.json
```

```bash
curl -fsS https://cn.invarlab.com/release.json
```

逐文件比对两边与某次构建是否一致：

```bash
python scripts/verify-live.py --manifest build/release-manifest.json --host www.invarlab.com --host cn.invarlab.com
```

这里的清单必须来自线上那个提交的构建。可以从对应发布的 `release-<sha>` 产物里取。

## 证书到期提醒

`scripts/check-certs.py` 不需要任何密钥。证书在 30 天内到期时输出 WARN，15 天内到期或无法验证时输出 FAIL 并返回非零。

建议的提醒节点是到期前 30、15、7 天。两家平台正常情况下会自动续期，证书通常在到期前就已更换，所以出现 WARN 本身就值得查看控制台。

要做成自动提醒，可以加一个按计划运行的 GitHub Actions 工作流调用这个脚本，失败时 GitHub 会给仓库所有者发邮件。这个工作流目前没有创建，需要站长同意后再加。

## 更新内容

见 `docs/CONTENT_GUIDE.md`。流程：改 Markdown 或 `data/` → 本地 `bash scripts/build.sh` 和 `npx playwright test` → PR → CI 通过 → 合并 → 站长触发生产发布。

## 更新工具版本

不使用 `latest`。每次升级都是一次有记录的改动。

**Hugo：**

1. 从 Hugo 官方发布页确认新版本号，阅读其间的变更说明。
2. 修改 `.hugo-version`。
3. 从该版本的官方 checksums 文件取出 `linux-amd64.tar.gz` 的 SHA-256，更新 `scripts/hugo-checksums.txt`。
4. 本地安装同一版本，运行构建和全部测试。构建把任何警告都当作失败，弃用提示会在这一步暴露。

**Node.js：** 修改 `.nvmrc`，选仍在支持期内的 LTS 版本。

**Playwright 和 axe：** 修改 `package.json` 里的精确版本号，运行 `npm install`，提交更新后的 `package-lock.json`，再运行 `npx playwright install chromium` 和全部测试。

**部署 CLI：** 修改 `tools/deploy/package.json`，在该目录运行 `npm install --package-lock-only --ignore-scripts`。然后运行 `npx wrangler pages deploy --help` 和 `npx edgeone makers deploy --help`，核对 `deploy.yml` 里用到的每个参数仍然存在、默认值没有变。尤其要看 EdgeOne 的 `-a` 参数。

**GitHub Actions：** 工作流里的 action 固定到完整 commit SHA，行尾注释写明版本号。升级时两处一起改，并核对 SHA 确实属于官方仓库的那个标签。

## 备份

- 仓库：在本地保留一份完整克隆，另存一份到与 GitHub 无关的地方（例如另一块硬盘）。
- 发布产物：每次生产发布的 `release-<sha>` 产物在 GitHub 上保留 90 天。每季度把当前线上版本的产物下载存档。
- DNS：每次改动前后各导出一份完整记录。
- 平台设置：给两个控制台的域名绑定页和项目设置页截图存档。截图里不要出现 Token。

## 故障排查

先判断问题出在哪一层。

| 现象 | 先查什么 |
|---|---|
| 域名无法解析，或解析到意外的目标 | `dig +short www.invarlab.com CNAME`，对照 DNS 备份 |
| 浏览器报证书错误 | `python scripts/check-certs.py <域名>`，再看平台控制台的证书状态 |
| 能连上但返回 4xx 或 5xx | 平台控制台的部署状态和域名绑定状态 |
| 两个入口内容不同 | 比较两边的 `/release.json`，运行 `verify-live.py` |
| 页面样式丢失 | 浏览器开发者工具的网络面板，看 `/css/` 下的文件是否 200，以及是否有 CSP 报错 |
| 大陆打不开，海外正常 | 用大陆真实网络测 `cn` 域名。未备案时这不属于可保证的范围 |
| 只有某个地区或运营商异常 | 记录地区、运营商、时间、测速工具的结果，不急于改配置 |

验证某个 CDN 节点的实际证书，可以在确认 IP 来源后使用：

```bash
curl --resolve www.invarlab.com:443:<节点IP> https://www.invarlab.com/release.json
```

这条命令保留原始主机名和证书校验，但只能说明那一个节点的情况。

不要为了排障而关闭证书校验、临时改 DNS 指向未知地址，或在控制台里开启不了解的付费功能。

## 凭据泄漏时

发现 Token 出现在提交、日志、截图或聊天记录里时：

1. 立即停止相关的发布工作流。
2. 通知站长。由站长在对应平台**撤销**该 Token 并重新生成，再更新 GitHub `production` 环境里的值。
3. 检查该 Token 有效期间的平台操作记录和部署记录。
4. 检查 Git 历史和 Actions 日志里是否还有副本。

只删除工作目录里的文件不算处置完毕。已经进入 Git 历史或日志的凭据必须作废。

## 费用

初期只使用已确认的域名和两家平台的免费额度。不开启自动升级，不购买服务器。任何会产生费用的操作都先暂停，由站长比较方案后决定。域名续费、平台流量、Actions 用量、DNS 套餐的实际价格以站长账户里看到的为准。是否开启自动续费由站长本人决定和设置。

## 搜索引擎

首次上线并经站长确认后，再向 Google Search Console 和百度搜索资源平台提交 `https://www.invarlab.com/sitemap.xml`。验证所需的 TXT 记录由站长添加。站点不安装任何统计脚本。镜像域名的页面 canonical 都指向主域名，不单独提交。
