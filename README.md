# ResearchGuard

**适用于 Codex 与 DeepSeek Harness（DSH）的研究核验 Skill** · v1.0.0 · Python 3.9+

ResearchGuard helps review proofs, check experiment coverage and match tool calls to recorded results. The included Python checks run offline.

> **做了 1,200 次测试，零失败。能说明程序在异常退出后可以恢复吗？**
>
> 如果测试从未触发异常退出，恢复功能就一次也没测到。下一步应当构造一次可控的异常退出，检查重启后能否找回预期数据。

ResearchGuard 把研究结论拆成可以逐项核对的问题。它会指出证据在哪、结论能说到哪一步，以及补哪一条证据最有用。

## 一分钟试用

下载仓库并解压，在包含本 README 的目录中运行下面两行。无需安装 Skill 或配置 API 密钥。

```sh
cd research-guard
python -B -X utf8 scripts/audit.py --demo
```

内置演示会报告两个未覆盖的条件。

| 测试条件 | 实际命中 / 总样本 | 失败 | 证据支持的判断 |
| --- | ---: | ---: | --- |
| 异常退出后恢复 | 0 / 1,200 | 0 | 未测到恢复行为 |
| 空输入 | 0 / 800 | 0 | 未测到空输入 |
| 普通输入 | 5 / 20 | 0 | 仅在命中的 5 个样本中未见失败 |

演示故意返回退出码 `1`，提示有项目需要核查。脚本只核算输入的计数。要确认实验是否实际运行，还要核对原始记录。

## 在 Codex 和 DSH 中使用

将仓库中的 [research-guard](research-guard/) 文件夹完整复制到下列任一技能目录。两端可共用一份。安装后，`research-guard` 下应直接包含 [SKILL.md](research-guard/SKILL.md)、`agents`、`references` 和 `scripts`。

| 使用范围 | 技能目录 |
| --- | --- |
| Windows 当前用户 | `%USERPROFILE%\.agents\skills\` |
| macOS 或 Linux 当前用户 | `~/.agents/skills/` |
| 仅当前项目 | `项目根目录/.agents/skills/` |

打开新会话。在 Codex 输入 `$research-guard`，或在 DSH 技能列表选择 `research-guard`。可以先试这条指令。

> 请使用 research-guard 核对自带的模拟事件示例。列出哪一行只是调用样式的文字，哪两行是配对的请求和回执，哪次请求还缺回执。只读示例文件。

### 适合交给它的问题

| 场景 | 可以直接问 |
| --- | --- |
| 选题预审 | 这份方案最容易被推翻的假设是什么？先给出能检验它的最小实验。 |
| 证明核查 | 作者从“存在一个可行解”推到了“这是最优解”。请定位最早缺少依据的那一步。 |
| 工具执行 | 根据这段脱敏日志，哪些调用有回执，哪些有明确退出状态？请给出行号。 |
| 投稿准备 | 对照我提供的论文，逐项列出已有方法、可验证的差异和仍需查新的主张。 |

这些审查由助手依据[审查要点](research-guard/references/review.md)完成。数学证明仍需独立验证，有限样本不能证明一般命题。

## 再试两个离线示例

继续在 `research-guard` 目录下运行。若本机使用 `python3`，请将命令中的 `python` 换成 `python3`。

### 工具调用记录

```sh
python -B -X utf8 scripts/audit.py events references/example-events.jsonl
```

在[模拟日志](research-guard/references/example-events.jsonl)中，第 1 行只有调用样式的文字，第 2、3 行是一对请求与回执，第 4 行有请求但缺回执。脚本返回 `1`。日志可能被截断，缺少回执时无法判定调用是否成功。

自己的实验计数可参照[计数示例](research-guard/references/example-counts.json)，使用 `python -B -X utf8 scripts/audit.py counts my-counts.json` 核对。支持的事件格式和退出码见[证据格式](research-guard/references/evidence.md)。

### 网格三区重划（ReCom）

```sh
python -B -X utf8 scripts/check.py --demo
```

在同一张 6×6 网格上，[两条示例路径](research-guard/references/example.json)都通过面积、共边连通和重划规则检查。忽略区域名称后，它们的终点相同。直接重划改变 2 格，分两步累计改变 4 格次。这个比较只针对给出的路径，无法断言全局最优。详见[网格核验说明](research-guard/references/recom.md)。

## 数据与隐私

两个 Python 脚本不访问网络、不自动收集会话，也不执行日志里的命令。普通示例仅使用标准库，直接读取 Zstandard 压缩日志时另需 `zstandard`。通过 AI 助手分析材料时，宿主可能将输入和工具输出发送给模型。请只提供获准使用的脱敏片段。
