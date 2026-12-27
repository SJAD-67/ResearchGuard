# ResearchGuard · 科研证据核验

**一份数据、一篇文献或一次实验，究竟能支持多强的结论？**

ResearchGuard 是适用于 **Codex** 和 **DeepSeek Harness（DSH）** 的科研核验 Skill。它帮你把研究结论逐条对应到原始材料，找出缺少依据的地方，并建议如何改写结论或补充验证。

[下载 ZIP](https://github.com/SJAD-67/ResearchGuard/archive/refs/heads/main.zip) · [使用示例](#使用示例) · [安装与调用](#安装与调用) · [离线检查](#离线检查) · [MIT 许可证](LICENSE)

## 什么时候用

| 研究阶段 | 提供的材料 | 希望弄清的问题 |
| --- | --- | --- |
| 设计研究 | 研究问题、方案、资源限制 | 哪个假设一旦不成立，就值得改变方案？怎样先做一次低成本检验？ |
| 阅读文献 | 自己的引述、原文和出处 | 原文真的支持这句话吗？引用时有没有漏掉适用条件？ |
| 分析结果 | 样本说明、结果表、分析过程 | 比较口径是否一致？能否从样本推到总体，或从相关性推到因果关系？ |
| 复核 AI 工作 | 运行记录、输出文件、分析报告 | 哪些步骤有执行记录？报告中的数字能否追溯到相应输出？ |
| 撰写与投稿 | 摘要、方法、结果和相关工作 | 哪些表述超出了证据范围？与已有工作的差异具体在哪里？ |

## 使用示例

下面是一段虚构的研究报告。安装后，可以把这段话直接发给助手。

```text
请用 research-guard 核验报告中的结论。标出依据，给出可以保留的表述，
再指出最值得补做的一项比较。

结论：新工具让团队撰写报告的平均耗时缩短了 20%。
表 1：同一团队上月完成 20 份报告，平均每份 50 分钟。
      本月完成 20 份报告，平均每份 40 分钟。
方法：本月同时启用了新工具和精简版报告模板。
```

### 核验结果示例

| 主张 | 依据 | 判断 |
| --- | --- | --- |
| 平均每份报告耗时下降 20% | 表 1，平均值从 50 分钟降到 40 分钟 | 按表中数字计算，降幅为 (50 − 40) / 50 = 20%。 |
| 新工具带来了全部降幅 | 方法部分记录了两项同时发生的变化 | 现有比较无法分离工具和模板各自的影响。 |

**可写入报告的表述**

> 团队本月同时启用了新工具和精简版模板。与上月相比，平均每份报告的撰写时间从 50 分钟降至 40 分钟，下降了 20%。

**下一步**　若要估计工具本身的作用，可以固定模板，将难度相近的任务随机分配到使用和不使用工具的两组，按相同标准记录耗时与成品质量。

核验自己的研究时，可以指定表号、原文段落或日志行号，让助手把每个判断对应到具体出处。

## 安装与调用

[下载仓库 ZIP](https://github.com/SJAD-67/ResearchGuard/archive/refs/heads/main.zip) 并解压，打开 `ResearchGuard-main`，把里面的 [`research-guard`](research-guard/) 文件夹复制到下列任一位置。Codex 和 DSH 可共用一份。

| 使用范围 | 安装后的入口文件 |
| --- | --- |
| Windows 当前用户 | `%USERPROFILE%\.agents\skills\research-guard\SKILL.md` |
| macOS 或 Linux 当前用户 | `~/.agents/skills/research-guard/SKILL.md` |
| 仅当前项目 | `项目根目录/.agents/skills/research-guard/SKILL.md` |

打开新会话，在 [Codex](https://developers.openai.com/codex/skills/) 输入 `$research-guard`，或在 [DSH](https://deepseek-harness.github.io/deepseek-harness/reference/subsystems/skills) 的技能列表中选择 `research-guard`。如果找不到技能，检查安装路径中是否多了一层 `ResearchGuard-main`。

### 可以直接使用的提问

**开始研究前**

> 我准备按附件里的方案收集数据。请找出一个最可能改变研究结论的假设，说明怎样用现有材料先检验它。暂不启动实验。

**核对文献时**

> 请把综述第二段的每个判断与我提供的原文逐项对照。列出原文位置、适用条件和需要改写的句子。找不到依据时请标明。

**提交报告前**

> 请从摘要里选出最关键的三条结论，逐条追溯到方法、结果表或执行记录。指出哪一句需要收窄范围，哪一条还需要补充数据。

## 离线检查

文字审查可以直接在助手里完成。若有结构化的实验计数或工具日志，可用随附的 [`audit.py`](research-guard/scripts/audit.py) 独立核对，无需配置模型或 API 密钥。

下面两条命令在仓库根目录运行，需 Python 3.9 或更高版本。示例只用标准库。两条命令都故意返回退出码 `1`，表示发现需要复核的项目。

<details>
<summary><strong>实验覆盖</strong> · 某个条件下零失败，有多少样本实际测到了它？</summary>

```sh
python -B -X utf8 research-guard/scripts/audit.py --demo
```

[示例计数](research-guard/references/example-counts.json)中，异常恢复组的 1,200 个样本没有一次触发目标条件，空输入组也没有命中。普通输入组有 5 次命中且未见失败。三组结果应分别解释。

</details>

<details>
<summary><strong>执行记录</strong> · 哪次工具请求缺少回执？</summary>

```sh
python -B -X utf8 research-guard/scripts/audit.py events research-guard/references/example-events.jsonl
```

[模拟日志](research-guard/references/example-events.jsonl)第 1 行是调用样式的文字，第 2、3 行是配对的请求和回执，第 4 行只有请求。日志可能被截断，缺少回执时无法判定调用结果。确认结果是否正确还要核对产物。

</details>

自定义输入格式、支持的事件类型和退出码见[证据格式](research-guard/references/evidence.md)。读取压缩的 Zstandard 日志另需 `zstandard`。

## 结论与数据边界

- **材料范围**　核验结果取决于提供的证据。程序能检查输入的计数与事件结构，无法单凭这些记录确认原始数据真实、分析方法正确或研究具有首创性。
- **数据处理**　本地脚本不联网、不自动读取其他会话，也不执行日志中的命令。使用 AI 助手时，宿主可能把输入和工具输出发送给模型。请使用获准分析的脱敏材料。

[审查方法](research-guard/references/review.md) · [技能说明](research-guard/SKILL.md) · [反馈问题](https://github.com/SJAD-67/ResearchGuard/issues)
