# DNS 与 TLS

所有真实 DNS 变更都由站长本人执行。Claude 只负责写说明和事后验证。

截至 2026-12-07，域名尚未购买，本文里的记录值都是“待控制台给出”。不要照抄任何示例值。

## 基本安排

- 域名：`invarlab.com`（暂定，待站长确认可注册并购买）。
- 权威 DNS：DNSPod。不要为了接入 Cloudflare Pages 把整个域名的 NS 迁到 Cloudflare。
- 改动任何记录之前，先导出当前的全部 DNS 记录并保存。
- 不删除、不改动已有的 MX、SPF、DKIM、DMARC、CAA 记录。

## 第一阶段：两个独立入口

目标状态：`www.invarlab.com` 走 Cloudflare Pages，`cn.invarlab.com` 走 EdgeOne Pages。两个入口内容相同，互不依赖。

### www → Cloudflare Pages [站长]

1. 在 Cloudflare Pages 项目的 Custom domains 里添加 `www.invarlab.com`。**必须先在这里添加域名**，只加 DNS 记录是不够的。
2. 控制台会给出一个 CNAME 目标。在 DNSPod 添加：主机记录 `www`，线路“默认”，类型 CNAME，值为控制台给出的目标。
3. 等控制台显示域名已激活、证书已签发。
4. 用浏览器打开 `https://www.invarlab.com/`，确认证书有效、内容正确。

### cn → EdgeOne Pages [站长]

1. 在 EdgeOne Pages 项目里添加自定义域名 `cn.invarlab.com`。
2. 按控制台提示在 DNSPod 添加：主机记录 `cn`，线路“默认”，类型 CNAME，值为控制台给出的目标。如果控制台还要求添加验证记录（TXT 或 CNAME），照样添加并长期保留，证书续期可能还要用。
3. 等证书签发完成。
4. 用浏览器打开 `https://cn.invarlab.com/`，确认证书有效、内容正确。

EdgeOne 官方文档说明：未备案时，不含大陆节点的项目，其平台默认域名从大陆访问可能返回 401。绑定自定义域名才是稳定入口。所以不要用默认域名在大陆的表现来判断正式站点是否可用。

### 第一阶段 DNS 表

| 主机 | 线路 | 类型 | 目标 | TTL |
|---|---|---|---|---|
| `www` | 默认 | CNAME | Cloudflare Pages 控制台给出的目标 | 600 秒，或套餐允许的最小值 |
| `cn` | 默认 | CNAME | EdgeOne Pages 控制台给出的目标 | 同上 |
| 平台要求的验证子域 | 默认 | 按控制台 | 按控制台 | 同上 |
| `@`（根域） | — | — | 暂不配置，见下 | — |

### 验证 [Claude，站长协助]

两个域名都通过浏览器检查后，站长在 GitHub `production` 环境里填上变量 `PRIMARY_HOST` 和 `CN_HOST`。之后可以在本地运行：

```bash
python scripts/verify-live.py --manifest build/release-manifest.json --host www.invarlab.com --host cn.invarlab.com
```

```bash
python scripts/check-certs.py www.invarlab.com cn.invarlab.com
```

基础诊断命令：

```bash
dig +short www.invarlab.com CNAME
```

```bash
curl -I https://www.invarlab.com/
```

```bash
curl -fsS https://cn.invarlab.com/release.json
```

这些检查只反映运行它们的那台机器的网络。大陆可达性必须用大陆真实网络测，见 `docs/QA.md`。

两个域名实测通过后，把 `data/lab.yaml` 里的 `cn_mirror_enabled` 改为 `true` 并重新发布，页脚才会出现“中国大陆访问入口”链接。

### 根域 invarlab.com

目标是让 `https://invarlab.com/任意路径` 以 301 或 308 跳到 `https://www.invarlab.com/同一路径`，并保留查询参数。

限制：

- DNS 本身不能做 HTTP 跳转。
- 根域不能用标准 CNAME，否则会破坏同名的其他记录。
- DNSPod 的“URL 转发”记录要求域名已备案，未备案时不能用。

可行的做法取决于托管商是否支持在外部 DNS 下接入根域并签发证书。这一点需要站长在两家控制台里实际确认。

如果都不支持，就先只上线 `www` 和 `cn`，不为根域买服务器，也不迁移 NS。根域没有生效之前，对外只宣传 `www.invarlab.com`。此项记录在 `KNOWN_ISSUES.md`。

## HTTPS 与安全头

- 两个平台都自动签发证书。任何时候都不要用关闭证书校验或忽略浏览器警告的方式“解决”证书问题。
- 安全响应头在 `static/_headers`（Cloudflare）和 `static/edgeone.json`（EdgeOne）里，内容相同。
- **HSTS 目前没有开启。** 等两个域名的 HTTPS 稳定运行一段时间后再评估。共享域名阶段稳定之前，不要加 `includeSubDomains` 或 `preload`。

## 第二阶段（可选）：同一域名分线路

目标：`www.invarlab.com` 在大陆解析到 EdgeOne，在海外解析到 Cloudflare。

**这是高风险的可选项，不是上线前提。** 一个域名同时绑定在两家托管平台上，它的域名状态和证书续期能否长期稳定，目前没有任何一方给出联合保证。首次签发成功不代表续期也会成功。Cloudflare 的文档说明，DNS 不再指向 Pages 目标时，自定义域名可能失活。

### 预演 [站长操作，Claude 验证]

先用一个测试子域做，例如 `dual-test.invarlab.com`。这个子域只给 QA 用，不进站点地图。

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

如果将来考虑启用大陆节点，先向腾讯云和当地主管部门确认：与团队真实性质相符的备案主体、域名、接入的云资源和内容要求。不能用个人主页的名义为团体网站备案，也不能绕过备案要求。获批之后才按平台流程启用，并重新验证 DNS、证书和合规标识。
