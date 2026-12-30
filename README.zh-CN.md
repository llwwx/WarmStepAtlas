<div align="center">

[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/WarmStepAtlas/actions/workflows/ci.yml)

<img src="assets/banner.zh-CN.svg" alt="WarmStepAtlas · 从断点续训，还是重新开始？" width="100%">

**用预热与衰减计划核对学习率日志，定位步数偏移或恢复训练时的意外重启。**

[交互演示](#交互演示) · [快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

</div>

## 一分钟试跑

训练从全局第 3 步恢复，接下来三次学习率应为 0.75、0.5、0.25。日志却是 0、0.5、1，恰好与初始预热一致。

在仓库根目录用 Python 3.11 或更高版本运行

```bash
python warmstepatlas.py examples/resume.json --json
```

[输入](examples/resume.json) → [完整报告](examples/resume.report.json)，`REVIEW`，退出码 `1`。

<img src="assets/concept.zh-CN.svg" alt="全局第 3、4、5 步的日志学习率从 0 升到 1，续训计划却应从 0.75 降到 0.25。" width="100%">

> 检查调度器状态是否已恢复。三条日志都符合从局部第 0 步重新开始的结果，其中两条和续训计划不符。

<details>
<summary>查看 JSON 示例</summary>

输入

```json
{"peak":1,"floor":0,"warmup":2,"total":7,"decay":"linear","resume_step":3,"records":[{"step":0,"lr":0},{"step":1,"lr":0.5},{"step":2,"lr":1}]}
```

报告中的 `summary`

```json
{
  "observations": 3,
  "mismatches": 2,
  "max_abs_error": 0.75,
  "best_offset": "0",
  "resume_step": 3,
  "restart_mismatches": 0,
  "matches_restart_only": true
}
```

</details>

## 如何判断重启迹象

将 `resume_step` 设为恢复后第一次更新对应的全局优化器步号。记录中的步号从局部 0 开始。全局步号为 `resume_step + step`，必须小于原始 `total`。保留原始峰值、预热长度、下限及衰减方式。明细同时保留局部和全局编号。

只有全部观测都符合从零开始的调度，而且至少一条不符合续训调度时，`matches_restart_only` 才为真。恒定或稀疏日志可能同时符合两者，无法据此断定重启。最终判定始终以预期全局调度为准。日志已使用全局步号时省略该字段。

## 交互演示

在本地打开 [demo/index.html](demo/index.html)，点击右上角的 **简体中文**。页面默认载入 **断点续训** 样例。

依次选择全局步 4 和 5。只有中间这一点同时符合续训计划和重启计划。

<img src="assets/browser.png" alt="逐步对照优化器更新时的预期学习率与实际记录。" width="100%">

[观看中文演示](assets/walkthrough.zh-CN.mp4) · 13.5 秒，无声，中文字幕。

## 为什么用 WarmStepAtlas

- 预热提前一步。
- 恢复训练后调度错位。
- 日志记录了下一步的学习率。

## 工作原理

按优化器更新步号，逐条将日志中的学习率与指定的线性预热和衰减曲线比较。检查整段序列是否统一提前或滞后一步，区分系统性错位和局部偏差。

## 快速开始

也可以打开 [demo/index.html](demo/index.html)，切换到中文后任选三组样例之一，或编辑 JSON 并点击 **重新分析**。

在仓库根目录使用 **Python 3.11 或更高版本** 即可运行，只需标准库。

```bash
python warmstepatlas.py examples/clean.json
python -m pip install .
warmstepatlas examples/clean.json --json
```

下一条命令预期返回退出码 1。查看报告即可定位触发复核的原因。

```bash
warmstepatlas examples/flagged.json
```

<img src="assets/demo.zh-CN.svg" alt="WarmStepAtlas 终端实录，clean.json 退出码 0，flagged.json 退出码 1" width="100%">

## 集成示例

### 只改一处，验证判定边界

在内存中修改通过检查的样例，观察判定如何改变。原文件保持不变。

```python
import json
from pathlib import Path
from warmstepatlas import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["records"][1]["lr"] = 0.01
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

预期摘要

```json
{
  "observations": 7,
  "mismatches": 1,
  "max_abs_error": 0.005,
  "best_offset": "0"
}
```

### 持续集成检查

安装后可在流水线中运行通过样例并保存 JSON 报告。将输入路径换成自己的文件即可执行相同检查。

```bash
warmstepatlas examples/clean.json --json > report.json
```

## 输入与输出

`records` 的每项包含唯一的优化器更新步号 `step` 和实际学习率 `lr`。默认使用全局步号，设置 `resume_step` 后改用局部步号。`decay` 可选 `cosine`、`linear` 或 `constant`。`tolerance` 表示允许的绝对误差。

下表列出 [clean.json](examples/clean.json) 和 [flagged.json](examples/flagged.json) 的字段。括号内为集合大小，横线表示该样例未提供此字段。

| 输入字段 | clean | flagged |
| --- | --- | --- |
| `peak` | `0.01` | `0.01` |
| `floor` | `0` | `0` |
| `warmup` | `2` | `2` |
| `total` | `7` | `7` |
| `decay` | `linear` | `linear` |
| `records` | 数组 (7) | 数组 (6) |

报告包含版本 `schema_version`、布尔判定 `ok`、摘要 `summary` 和明细 `details`。以下为两份样例的实测摘要。

| 摘要字段 | clean | flagged |
| --- | --- | --- |
| `observations` | `7` | `6` |
| `mismatches` | `0` | `6` |
| `max_abs_error` | `4.336808689942018e-19` | `0.005` |
| `best_offset` | `0` | `1` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## 命令行参考

```text
warmstepatlas [-h] [--version] [--json] input
```

使用 `--json` 输出结构化报告，`--version` 查看版本，`-h` 显示帮助。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 输入通过了所配置的检查。 |
| 1 | 输入有效，检查结果需要复核。请查看 `details`。 |
| 2 | 命令或输入有误。请查看标准错误流后再试。 |

## 适用范围与限制

记录每次更新前实际采用的学习率，不假定框架的调度器调用顺序。启用预热时从零开始，在 `warmup` 步达到 `peak`。线性与余弦衰减在 `total - 1` 步达到 `floor`，恒定调度忽略 `floor`。

## 相关接口

[PyTorch 优化器与调度器文档](https://docs.pytorch.org/docs/stable/optim.html)介绍了如何生成学习率序列。WarmStepAtlas 使用明确指定的参考调度，核对每次优化器更新实际采用的学习率。

## 开发验证

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，仅用标准库，版本 0.1.0，0BSD" width="490">

仓库的[工作流](.github/workflows/ci.yml)覆盖 Linux、Windows、macOS 和 Python 3.11、3.12。可在干净的环境中从仓库根目录用 Bash 复核。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[测试](tests/) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 许可证

[Zero-Clause BSD (0BSD)](LICENSE)
