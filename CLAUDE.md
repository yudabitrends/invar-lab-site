# CLAUDE.md — INVAR Lab 官网开发规则

本文件是给 Claude Code 的持久规则，提炼自项目任务书。不含任何密钥。

## 项目是什么

INVAR Lab 的双语静态官网。Hugo 0.171.1 标准版加自定义主题，英文在 `/`，中文在 `/zh/`。同一份 `public/` 部署到 Cloudflare Pages 和 EdgeOne Pages。

## 不可违反的规则

1. **品牌值只有一个来源：`data/lab.yaml`。** 模板从这里读，不在页面里硬编码。
2. **正式名称是 INVAR Lab，大小写固定。** 中文名尚未确定（`name_zh: null`）。中文页面也写 INVAR Lab。不要翻译成“因瓦实验室”或任何别的名字，也不要显示“中文名待定”这类占位文字。
3. **品牌副标题是 Learning · Information · Structure。** 不是 Inference，也不是 Signal Processing。
4. **不编造任何内容。** 没有核实的论文、DOI、奖项、引用量、成员、头像、职务、机构隶属、新闻、邮箱一律不写。没有内容就用简洁的空状态。
5. **`null` 表示未确认，页面上完全隐藏该元素。**
6. **页面渲染不依赖任何第三方网络资源。** 字体、CSS、JS、图片都随站分发。不用 Google Fonts、任何统计或跟踪脚本、外部 CDN、YouTube 嵌入、reCAPTCHA。访客主动点击的普通外链不受限。
7. **站内链接和资源一律用根相对路径**（模板里用 `.RelPermalink`）。只有 canonical、hreflang、OG 元数据和 RSS 用绝对地址（`.Permalink`）。这样国内镜像不会把访客带回国际主站。
8. **纯静态。** 没有数据库、后端、登录、边缘函数、表单。
9. **语言由访客自己切换。** 不按 IP 或浏览器语言跳转。
10. **不使用内联脚本和内联样式**（JSON-LD 数据块除外），以保持严格的 CSP。

## 账号与部署边界

- 注册账号、买域名、付款、实名、接受条款、授权、生成或录入密钥、改真实 DNS、绑定域名、备案：只能由站长 Yuda Bi 本人做。Claude 可以写操作说明，不能代做。
- 不索要、不输出、不写入任何真实密码、Token、私钥。密钥只在 GitHub `production` 环境里。
- 生产发布、首次推送、公开仓库、DNS 切换都需要站长明确确认。
- 不强推，不删除已有仓库，不清空 DNS 记录，不改已有邮件配置。
- 未实测的项目不能标 PASS。不编造测试结果或部署状态。

## 常用命令（Git Bash，仓库根目录）

```bash
bash scripts/build.sh                                  # 生产构建 + 全部静态检查
python -m unittest discover -s tests/python -v        # 检查脚本的单元测试
npx playwright test                                   # 浏览器测试（针对 public/）
hugo server                                           # 本地预览
node scripts/render-brand.mjs                         # 重新渲染位图品牌资产
```

本机的 Python 不在 PATH 中时，设置 `PYTHON=/path/to/python` 再运行 `build.sh`。

## 改动后必须做的事

1. `bash scripts/build.sh` 返回 0。
2. `npx playwright test` 全部通过。
3. 改了检查脚本，就同时改 `tests/python/` 下的单元测试。
4. 改了中文或英文页面，对应的另一种语言也要改。每个页面都必须有译文，否则构建后的内容检查会失败。
5. 更新 `IMPLEMENTATION_STATUS.md` 和 `docs/QA.md` 中受影响的行，写明实际运行的命令和结果。

## 代码约定

- Hugo 0.171 的新模板体系：模板直接放在 `layouts/`，局部模板在 `layouts/_partials/`。数据用 `hugo.Data`，多站点用 `hugo.Sites`（`site.Data`、`site.Sites` 已移除）。
- 数据文件里的双语字段用 `_en` / `_zh` 后缀，模板用 `partial "l.html" (dict "o" . "k" "title")` 取值，缺中文时回退到英文。
- 数据合规规则写在 `layouts/_partials/validate-data.html`，违规时用 `errorf` 让构建失败。
- 页面日期按 UTC 计算。日期在未来的页面不会发布。不要用当前时间生成内容。
- Python 脚本只用标准库。Node 只用于开发工具。
- GitHub Actions 的 action 固定到完整 commit SHA。工具版本不写 `latest`。
- 更新 Hugo 版本时，同时改 `.hugo-version` 和 `scripts/hugo-checksums.txt`。

## 文档位置

| 主题 | 文件 |
|---|---|
| 当前进度与证据 | `IMPLEMENTATION_STATUS.md` |
| 站长待办 | `OWNER_CHECKLIST.md` |
| 未解决问题 | `KNOWN_ISSUES.md` |
| 内容与数据字典 | `docs/CONTENT_GUIDE.md`、`docs/CONTENT_REVIEW.md` |
| 部署与回滚 | `docs/DEPLOYMENT.md` |
| DNS、证书、共享域名 | `docs/DNS-TLS.md` |
| 测试方法与结果 | `docs/QA.md` |
| 品牌规范 | `docs/BRAND.md` |
| 日常运维 | `docs/OPERATIONS.md` |
