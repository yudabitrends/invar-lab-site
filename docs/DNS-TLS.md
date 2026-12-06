# DNS 与 TLS

所有真实 DNS 变更都由站长本人执行。Claude 只负责写说明和事后验证。

截至 2026-12-07：域名 `invarlab.org` 已由站长在 Cloudflare Registrar 注册，域名服务器是 Cloudflare 的 `dawn.ns.cloudflare.com` 和 `ricardo.ns.cloudflare.com`（用 `nslookup -type=NS invarlab.org 1.1.1.1` 查到）。`www` 和根域还没有任何解析记录。本文里没有实测过的记录值都写作“按控制台”，不要照抄任何示例值。

## 基本安排

- 域名：`invarlab.org`，注册商是 Cloudflare Registrar。
- 权威 DNS：Cloudflare。Cloudflare 官方说明，在它那里注册的域名只能使用 Cloudflare 的域名服务器，不支持第三方域名服务器。要换 DNS 服务商，只能先把域名转到别的注册商。
- 任务书原定的是腾讯云注册、DNSPod 解析。改用 Cloudflare 之后有三点不同：
  - 绑定 `www` 更简单，CNAME 由 Cloudflare 自动添加；根域跳转也有现成办法。
  - 第二阶段“同一域名分线路”依赖 DNSPod 的境内、境外线路，现在不能直接执行，见该节开头。
  - 域名能否办理 ICP 备案没有核实，见“备案”一节。
- 改动任何记录之前，先导出当前的全部 DNS 记录并保存（域名 → DNS → Records → Import and Export）。
- 不删除、不改动已有的 MX、SPF、DKIM、DMARC、CAA 记录。

## 第一阶段：两个独立入口

目标状态：`www.invarlab.org` 走 Cloudflare Pages，`cn.invarlab.org` 走 EdgeOne Pages。两个入口内容相同，互不依赖。

### www → Cloudflare Pages [站长]

1. Cloudflare 控制台 → Workers & Pages → 选中 Pages 项目 → Custom domains → Set up a custom domain。
2. 输入 `www.invarlab.org`，点 Continue，按页面提示确认 DNS 记录。域名和项目在同一个账号下，CNAME 由 Cloudflare 自动添加。
3. **不要自己到 DNS 页面手动加这条 CNAME。** 官方文档说明，没有先在 Pages 项目里关联域名就手动加记录，访问时会出现 522 错误。
4. 等页面显示域名已激活、证书已签发。
5. 用浏览器打开 `https://www.invarlab.org/`，确认证书有效、内容正确。

### cn → EdgeOne Pages [站长]

1. 在 EdgeOne Pages 项目里添加自定义域名 `cn.invarlab.org`。
2. 按控制台提示在 Cloudflare DNS 添加：名称 `cn`，类型 CNAME，值为 EdgeOne 控制台给出的目标，代理状态选 **DNS only**（灰色云朵）。如果开着代理，访客的请求会先经过 Cloudflare 再到 EdgeOne，这不是这个入口想要的效果，证书验证也可能失败。如果控制台还要求添加验证记录（TXT 或 CNAME），照样添加并长期保留，证书续期可能还要用。
3. 等证书签发完成。
4. 用浏览器打开 `https://cn.invarlab.org/`，确认证书有效、内容正确。

EdgeOne 官方文档说明：未备案时，不含大陆节点的项目，其平台默认域名从大陆访问可能返回 401。绑定自定义域名才是稳定入口。所以不要用默认域名在大陆的表现来判断正式站点是否可用。

### 第一阶段 DNS 表

| 名称 | 类型 | 目标 | 代理状态 | 谁来添加 |
|---|---|---|---|---|
| `www` | CNAME | Pages 项目的 `*.pages.dev` 地址 | 由 Cloudflare 设定 | Cloudflare 自动添加 |
| `cn` | CNAME | EdgeOne Pages 控制台给出的目标 | DNS only | 站长。暂缓 |
| EdgeOne 要求的验证子域 | 按控制台 | 按控制台 | DNS only | 站长。暂缓 |
| `@`（根域） | A | `192.0.2.1` | Proxied | 站长。配置跳转时添加，见下 |

### 验证 [Claude，站长协助]

两个域名都通过浏览器检查后，站长在 GitHub `production` 环境里填上变量 `PRIMARY_HOST` 和 `CN_HOST`。之后可以在本地运行：

```bash
python scripts/verify-live.py --manifest build/release-manifest.json --host www.invarlab.org --host cn.invarlab.org
```

```bash
python scripts/check-certs.py www.invarlab.org cn.invarlab.org
```

基础诊断命令：

```bash
dig +short www.invarlab.org CNAME
```

```bash
curl -I https://www.invarlab.org/
```

```bash
curl -fsS https://cn.invarlab.org/release.json
```

这些检查只反映运行它们的那台机器的网络。大陆可达性必须用大陆真实网络测，见 `docs/QA.md`。

两个域名实测通过后，把 `data/lab.yaml` 里的 `cn_mirror_enabled` 改为 `true` 并重新发布，页脚才会出现“中国大陆访问入口”链接。

### 根域 invarlab.org

目标是让 `https://invarlab.org/任意路径` 以 301 或 308 跳到 `https://www.invarlab.org/同一路径`，并保留查询参数。

DNS 本身不能做 HTTP 跳转，要靠 Cloudflare 的 Bulk Redirects。下面的步骤改写自 Cloudflare 的官方说明（原文是把 `www` 跳到根域，这里方向相反），**没有实测过**。`www` 生效之后再做。[站长]

1. 在域名的 DNS 记录里添加：类型 A，名称 `@`，IPv4 地址 `192.0.2.1`，代理状态 Proxied。这个地址只是占位，请求会被 Cloudflare 在边缘直接跳转，不会真的发到这个地址。
2. 在账号的 Bulk Redirects 页面新建一个列表，加一条：Source URL 填 `invarlab.org`，Target URL 填 `https://www.invarlab.org`，Status 选 301，参数勾选 Preserve query string、Subpath matching、Preserve path suffix。
3. **不要勾选 Include subdomains。** `www` 本身就是子域，勾上会让 `www` 跳到自己，形成循环。
4. 新建一条 Bulk Redirect Rule，使用上面的列表。
5. 验证：`curl -I https://invarlab.org/zh/research/?a=1`，应返回 301，`location` 为 `https://www.invarlab.org/zh/research/?a=1`。

根域跳转没有生效之前，对外只宣传 `www.invarlab.org`。此项记录在 `KNOWN_ISSUES.md`。

不采用“把根域也加为 Pages 自定义域名”的做法：那样两个地址会各自返回完整页面，而不是跳转。

## HTTPS 与安全头

- 两个平台都自动签发证书。任何时候都不要用关闭证书校验或忽略浏览器警告的方式“解决”证书问题。
- 安全响应头在 `static/_headers`（Cloudflare）和 `static/edgeone.json`（EdgeOne）里，内容相同。
- **HSTS 目前没有开启。** 等两个域名的 HTTPS 稳定运行一段时间后再评估。共享域名阶段稳定之前，不要加 `includeSubDomains` 或 `preload`。

## 第二阶段（可选）：同一域名分线路

目标：`www.invarlab.org` 在大陆解析到 EdgeOne，在海外解析到 Cloudflare。

**现状：这一节不能直接执行。** 下面的步骤是按 DNSPod 的境内、境外线路写的。域名现在由 Cloudflare 解析，普通 DNS 记录不分线路；Cloudflare 是否有价格可接受的等价功能没有核实。域名在 Cloudflare Registrar 时也不能把 DNS 换到 DNSPod。要做这一步，需要先把域名转到别的注册商，而新注册的域名在 60 天内不能转移。在此之前，面向大陆的入口只有独立的 `cn` 子域这一种做法。

**这是高风险的可选项，不是上线前提。** 一个域名同时绑定在两家托管平台上，它的域名状态和证书续期能否长期稳定，目前没有任何一方给出联合保证。首次签发成功不代表续期也会成功。Cloudflare 的文档说明，DNS 不再指向 Pages 目标时，自定义域名可能失活。

### 预演 [站长操作，Claude 验证]

先用一个测试子域做，例如 `dual-test.invarlab.org`。这个子域只给 QA 用，不进站点地图。

1. 保存当前 DNS 表和两个平台的域名、证书状态。
2. 确认两个平台都允许绑定这个测试域名。
3. Cloudflare 侧先完成域名验证和 HTTPS。
4. EdgeOne 侧优先用 DNS 方式验证域名归属和签发证书，严格按控制台给出的 `_acme-challenge` 或其他记录添加，并保留这些记录。
5. 检查 CAA 记录是否允许两家实际使用的 CA。不要无故删除已有的 CAA。
6. 两边证书都有效之后，再给测试域名添加“境内”“境外”“默认”三条线路的记录。
7. 用大陆多个运营商和海外多个地点的真实探针，检查解析结果、证书、HTTP 状态和 `/release.json` 的版本。
8. 持续观察两边控制台的域名状态是否变回待验证或失活，至少要覆盖一次证书续期。

DNSPod 的境内、境外线路是按递归 DNS 的来源判断的，不保证与每个访客的实际位置一致。使用公共 DNS 或 DoH 的访客可能被分到另一条线路。

### 生产 DNS 拟定表

只有预演通过并且站长明确批准后才改。

| 主机 | 线路 | 类型 | 值 |
|---|---|---|---|
| `www` | 境内 | CNAME | EdgeOne Pages 的实际目标 |
| `www` | 境外 | CNAME | Cloudflare Pages 的实际目标 |
| `www` | 默认 | CNAME | 实测更可靠的一侧 |
| `cn` | 默认 | CNAME | EdgeOne Pages 的实际目标，独立保留 |
| 验证子域 | 默认 | 按控制台 | 原有验证记录保留 |

切换前把 TTL 调到套餐允许的较短值。变更生效时间取决于各级缓存，没有固定的“几分钟内生效”。

分线路解析不等于健康检查或故障转移，也不保证每位访客都拿到最快的节点。

### 回退

出现以下任何一种情况，就退回第一阶段的独立域名架构：

- 任一平台拒绝共享绑定。
- 域名在任一平台失活。
- 证书续期失败。
- 大陆大面积超时。
- 两边版本不一致且无法解释。

回退步骤：站长按备份的 DNS 表，把 `www` 的默认线路指回国际主站，删除境内、境外线路记录，`cn` 保持独立指向 EdgeOne。Cloudflare 的自定义域名重新激活可能需要等待，不保证立即恢复。先验证证书和内容，再清理不再需要的测试记录，避免留下悬空的 CNAME。

### 上线分级

| 级别 | 含义 |
|---|---|
| `LOCAL_READY` | 本地构建与测试完成 |
| `DUAL_HOST_LIVE` | `www` 和 `cn` 两个域名实测通过 |
| `SHARED_HOST_TRIAL` | 共享域名预演通过，生产试运行 |
| `SHARED_HOST_STABLE` | 共享域名长期有效，证书续期有实测证据 |

当前级别见 `IMPLEMENTATION_STATUS.md`。不必追求最后一级，可靠性比形式统一重要。

## 备案

没有 ICP 备案时，只使用不含中国大陆节点的托管区域，并且不承诺大陆一定可达。

域名注册在 Cloudflare 这样的境外注册商时能否办理备案，没有核实。常见的说法是备案要求域名在境内注册商名下，如果属实，备案前要先把域名转入境内注册商。动手之前先向腾讯云确认，不要以本文为准。

如果将来考虑启用大陆节点，先向腾讯云和当地主管部门确认：与团队真实性质相符的备案主体、域名、接入的云资源和内容要求。不能用个人主页的名义为团体网站备案，也不能绕过备案要求。获批之后才按平台流程启用，并重新验证 DNS、证书和合规标识。
