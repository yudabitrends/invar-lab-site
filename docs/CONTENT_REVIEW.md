# 内容审核清单（站长确认）

站点首版的文字由 Claude 起草，全部来自任务书里给出的事实。下列各项需要站长逐条确认后才算可以正式发布。确认结果请直接改本文件的“结论”一栏。

## 首版待确认内容

| # | 内容 | 位置 | 说明 | 结论 |
|---|---|---|---|---|
| 1 | 英文简介 | `data/lab.yaml` → `intro_en` | 采用任务书建议稿原文 | 待确认 |
| 2 | 中文简介 | `data/lab.yaml` → `intro_zh` | 采用任务书原文 | 待确认 |
| 3 | 描述的中文写法“数学基础与科学发现” | `data/lab.yaml` → `description_zh` | 任务书只给了英文，中文是 Claude 的直译 | 待确认 |
| 4 | 组织身份声明（中英） | `data/lab.yaml` → `identity_statement_*` | Claude 起草：不是法人、不是高校官方机构、不是雇主 | 待确认 |
| 5 | 关于页的研究哲学与工作方式 | `content/*/about.md` | Claude 起草 | 待确认 |
| 6 | 三项方法论基础的简介 | `data/research.yaml` → `foundations` | Claude 起草，主题列表来自任务书 | 待确认 |
| 7 | 五个基本科学问题的定义 | `data/research.yaml` → `questions` | Claude 起草 | 待确认 |
| 8 | 七个应用方向的“数学问题”和“可检验任务” | `data/research.yaml` → `directions` | Claude 根据任务书示例起草，均为候选方向 | 待确认 |
| 9 | 九项研究计划的简介与开放问题 | `data/programs.yaml` | Claude 起草，名称来自任务书 | 待确认 |
| 10 | ICA 计划的状态 | `data/programs.yaml` → `ica-source-separation.status` | 目前标为 `proposed`。站长确认有真实进行中的工作后可改为 `active` | 待确认 |
| 11 | 其余八项计划的状态 | `data/programs.yaml` | 三项 `exploratory`，五项 `proposed` | 待确认 |
| 12 | ICA 计划详情页正文 | `content/*/programs/ica-source-separation.md` | Claude 起草，不含任何未公开论文信息 | 待确认 |
| 13 | 成立公告 | `content/*/news/invar-lab-established.md` | 只陈述创立日期这一事实。如不希望发布，删除两个文件即可，动态页会显示空状态 | 待确认 |
| 14 | 加入页的合作须知 | `content/*/join.md` | 明确不承诺职位、薪资、签证、学位、实习证明、署名 | 待确认 |
| 15 | 隐私说明 | `content/*/privacy.md` | 按当前实现撰写。上线后如托管商设置了 Cookie 或有其他变化，需要更新 | 待确认 |
| 16 | 创始人条目 | `data/people.yaml` | 只有姓名和 Founder 身份，没有职务、头像、主页、研究兴趣 | 待确认 |
| 17 | Wordmark 字形 | 见 `docs/BRAND.md` | 临时稿，用系统字体 | 待确认 |

## 首版刻意没有写的内容

这些内容没有可核实的来源，所以没有出现在网站上。站长提供后再添加。

- INVAR 这个名称的来源和含义。
- 创始人的职务、所在机构、履历、研究兴趣、头像、个人主页、ORCID。
- 任何论文。`data/publications.yaml` 目前为空，论文页显示空状态。
- 任何项目、教材、数据、代码。
- 公开邮箱、GitHub 地址。
- 其他成员或合作者。
- 资助、奖项、合作机构。

## 每次新增内容时的检查

### 成员

- [ ] 本人明确同意公开列出。
- [ ] 姓名、身份、主页、ORCID 已向本人核实。
- [ ] 头像由本人提供并许可使用。
- [ ] 没有使用其所在机构的 Logo。
- [ ] `updated` 写了核实日期。

### 论文

- [ ] 能在 DOI、出版社页面或预印本平台上查到。
- [ ] 标题、作者顺序、年份与公开记录一致。
- [ ] 状态如实：预印本没有写成已发表，审稿中的没有公开。
- [ ] `attribution` 正确：成立前或 INVAR Lab 之外的工作标为 `founder_prior_work`。
- [ ] 合作者不反对在本站列出。

### 新闻

- [ ] 事件真实发生，日期准确。
- [ ] 中英文两个文件都已写好。
- [ ] 不涉及未公开的稿件、审稿状态或私人事务。

### 项目与资源

- [ ] 链接已经可以公开访问。
- [ ] 写明了许可。资源还写明了版本。
- [ ] 第三方数据或代码的再分发符合其许可。
