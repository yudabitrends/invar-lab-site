# 内容维护指南

日常更新只改 Markdown 和 `data/` 下的 YAML。流程是：改文件 → 本地构建和测试 → PR → CI 通过 → 合并 → 站长触发生产发布。

新成员、论文、新闻、教材等公开内容，发布前都要站长批准。审核清单见 [CONTENT_REVIEW.md](CONTENT_REVIEW.md)。

## 基本规则

1. 只发布能核实的事实。没有内容时用空状态，不编造。
2. 值为 `null` 或空列表的字段，页面上不显示。不要填“待定”之类的占位文字，构建检查会拦截。
3. 每个页面都要有中英文两个版本，文件路径相同。缺一个，内容检查就会失败。
4. 没有正式中文译名的机构、论文、项目名保留英文。
5. 站内链接写根相对路径：英文页写 `/research/`，中文页写 `/zh/research/`。不要写带域名的完整地址。
6. 页面的 `date` 按 UTC 计算。日期在未来的页面不会发布。
7. 不发布私人事务、未公开稿件、未授权的合作者信息、未验证的履历。

## 页面与文件对应

| 页面 | 正文文件（`content/en/` 与 `content/zh/` 下各一份） | 数据来源 |
|---|---|---|
| 首页 `/` | `_index.md` | `lab.yaml`、`research.yaml`、`programs.yaml`、新闻 |
| 关于 `/about/` | `about.md` | `lab.yaml` |
| 研究 `/research/` | `research.md` | `research.yaml` |
| 研究计划 `/programs/` | `programs/_index.md`、`programs/<id>.md` | `programs.yaml` |
| 成员 `/people/` | `people.md` | `people.yaml` |
| 论文 `/publications/` | `publications.md` | `publications.yaml` |
| 项目 `/projects/` | `projects.md` | `projects.yaml` |
| 资源 `/resources/` | `resources.md` | `resources.yaml` |
| 动态 `/news/` | `news/_index.md`、`news/<slug>.md` | 无 |
| 加入 `/join/` | `join.md` | `lab.yaml`（联系渠道） |
| 联系 `/contact/` | `contact.md` | `lab.yaml`（联系渠道） |
| 隐私 `/privacy/` | `privacy.md` | 无 |

界面上的固定文字（按钮、小标题、空状态）在 `i18n/en.yaml` 和 `i18n/zh.yaml`。

## 数据字典

双语字段用 `_en` / `_zh` 后缀。缺少 `_zh` 时页面回退到 `_en`。`id` 一经发布不要改。

### `data/lab.yaml`

品牌与身份的唯一配置源，各字段含义见文件内注释。常改的几项：

| 字段 | 说明 |
|---|---|
| `contact_email` | 确认可用的公开邮箱。填写后联系页和加入页自动显示 |
| `github_org` | GitHub 用户名或组织名（不带网址） |
| `founder_profile_url` | 创始人个人主页，必须是 `https://` 地址 |
| `cn_mirror_enabled` | 国内镜像域名实测通过后改为 `true`，页脚才显示中国大陆访问入口 |

### `data/programs.yaml`

| 字段 | 必填 | 说明 |
|---|---|---|
| `id` | 是 | 稳定标识，也是详情页的文件名 |
| `title_en` / `title_zh` | 英文必填 | 计划名称 |
| `summary_en` / `summary_zh` | 英文必填 | 一两句话的简介 |
| `status` | 是 | `active`、`exploratory`、`proposed`、`archived` 之一 |
| `questions_en` / `questions_zh` | 否 | 开放问题列表 |
| `related_publication_ids` | 否 | 引用 `publications.yaml` 中的 `id` |
| `public_links` | 否 | 列表，每项含 `label` 和 `https://` 开头的 `url` |
| `last_reviewed` | 是 | 最近复核日期 |
| `featured` | 否 | `true` 时出现在首页“当前重点” |
| `has_page` | 否 | `true` 时必须存在两种语言的 `programs/<id>.md` |

状态的含义：

- `active`：站长确认正在开展的真实工作。只有站长可以把计划升级为这一状态。
- `exploratory`：调研与早期问题表述。
- `proposed`：计划开启的方向，不代表已有成果。
- `archived`：已结束。

研究计划不是部门。不要写“负责人”，不要暗示每个方向都有团队。

### `data/publications.yaml`

| 字段 | 必填 | 说明 |
|---|---|---|
| `id` | 是 | 稳定标识，例如 `bi2026-short-title` |
| `title` | 公开时必填 | 原始标题，不翻译 |
| `authors` | 公开时必填 | 列表，按发表时的原始顺序 |
| `year` | 公开时必填 | 整数 |
| `venue` | 已发表或已接收时必填 | 期刊或会议。只在有依据时填写 |
| `doi` | 否 | 不带 `https://doi.org/` 前缀 |
| `preprint_url` | 预印本必填 | arXiv 等公开链接 |
| `code_url` | 否 | 公开代码链接 |
| `status` | 是 | 见下 |
| `attribution` | 是 | `founder_prior_work` 或 `lab_related_work` |
| `abstract`、`tags`、`programs` | 否 | 摘要、标签、关联的计划 `id` |
| `public` | 是 | `true` 才显示 |

`status` 可取 `published`、`accepted`、`preprint`、`working_paper`、`technical_report`、`under_review`。

规则：

- `under_review` 的记录不得公开。不展示未公开论文的标题、审稿状态或目标期刊。
- 预印本只称预印本，不写成已被某期刊录用。
- `venue` 只在状态为已发表或已接收时显示。
- 成员在 INVAR Lab 成立之前或之外发表的工作，`attribution` 用 `founder_prior_work`，页面上单独分组，并注明不属于 INVAR Lab 成果。
- 论文的作者单位以论文实际署名为准，不改写成 INVAR Lab。
- 可以从 BibTeX 或 DOI 导入元数据，但必须人工核对后再把 `public` 设为 `true`。

### `data/people.yaml`

| 字段 | 说明 |
|---|---|
| `id`、`name` | 标识与显示名 |
| `role` | `founder`、`member`、`collaborator`、`alumni` 之一 |
| `position_en` / `position_zh` | 当前公开身份，按本人认可的写法 |
| `photo` | 站内路径，放在 `static/img/people/` 下，需本人许可 |
| `homepage`、`orcid` | 公开主页与 ORCID |
| `interests_en` / `interests_zh` | 研究兴趣列表 |
| `public` | 本人同意公开后才设为 `true` |
| `updated` | 最近核实日期 |

不添加占位成员、假头像、未经确认的职务。头像建议用 WebP，单张不超过 300 KiB。

### `data/projects.yaml` 与 `data/resources.yaml`

只列已经公开存在并获准发布的条目。公开条目必须有 `id`、`title_en`、`https://` 开头的 `url` 和 `license`。资源还应写明 `version`。

## 构建时的自动把关

以下情况会让构建或检查失败：

- 状态、归属类别、角色不在允许的取值内。
- `under_review` 的论文被设为公开。
- 已发表的论文既没有 DOI 也没有公开链接。
- 研究计划引用了不存在的论文 `id`，或 `has_page` 为真却缺少页面文件。
- 公开的项目或资源没有许可信息。
- 页面出现 `mailto:` 地址，但它不是 `lab.yaml` 里确认的 `contact_email`。
- 页面出现“因瓦”、旧副标题、Lorem ipsum、示例域名、TODO、“待定”等文字。
- 页面缺译文、缺标题、缺描述，或没有恰好一个一级标题。
- 页面引用了任何外部脚本、样式、图片、字体或嵌入框架。

规则的实现在 `layouts/_partials/validate-data.html`、`scripts/check-content.py` 和 `scripts/check-deps.py`。

## 图片

- 只用自己拥有或已获授权的图片，放在 `static/img/` 下。
- 优先 WebP 或 AVIF，单张目标不超过 300 KiB。SVG 和科研原始图不必转成位图。
- 每张有内容的图片都写 `alt`。纯装饰图写空的 `alt=""`。
