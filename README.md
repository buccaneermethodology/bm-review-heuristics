# 审查启发式 · Review Heuristics

保存按钮变灰，页面提示“已保存”。这时关掉页面再打开，最后一次修改还在吗？

**审查启发式**是一套可以直接阅读、也能交给 Codex 使用的审查方法。它从一句用户承诺出发，找出最容易漏测的操作顺序，设计一条正常对照，再说明看到什么就能排除疑点。适合审查需求、设计、代码变更、测试方案和运行记录。

**[正式版 v1.0.0](https://github.com/buccaneermethodology/bm-review-heuristics/releases/tag/v1.0.0)** · [直接读入口](review-heuristics/SKILL.md) · [选择方法](review-heuristics/references/index.md) · [订单案例](review-heuristics/references/examples/q01.md) · [MIT 许可证](LICENSE)

## 先看一次判断

[完整案例](review-heuristics/references/examples/q01.md)提供 6 家店的 22 笔订单、8 步操作和历史观测。按每笔金额严格大于门槛计算，初始门槛 200 元，合计 6,761 元。

1. 把门槛改成 500 元，合计 5,093 元。点保存，系统取出这份副本，开始检查名称。
2. 等待期间再改成 300 元，合计变为 5,787 元。旧保存这时才返回成功。
3. 先不要补存。核对原页的保存提示、按钮和条件，再独立打开同一份报表，检查实际读到的条件。

| 看到的结果 | 如何判断 |
|---|---|
| 原页是 300，重开是 500，页面声称全部已存且无法继续保存 | 已接受的修改没有保存，页面却让用户以为可以放心离开 |
| 重开是 500，原页明确标记 300 待保存，仍可保存 | 旧副本成功可以成立。继续保存并重开检查 300 是否真正写入 |
| 等待时明确禁止编辑，未接受 300 | 这个时间段内有保护。还要分别核对其他允许编辑的时间段 |

只有第一行是该案例记录的故障。其余是帮助排除误报的对照。复算金额不能证明某个产品当前仍有这一问题。

## 试用

无需安装即可读[多步骤交互](review-heuristics/references/multi-step.md)和[时序关系](review-heuristics/references/timing.md)。一个适合查“通知失败后重试，会不会再给已收到的人发一封”，另一个适合查“旧搜索结果晚到，会不会盖住新结果”。[相邻入口](review-heuristics/references/transfer.md)和[判断证据](review-heuristics/references/review.md)帮助限定结论。

在 Codex 中，可请内置的 `$skill-installer` 从 [v1.0.0 的技能目录](https://github.com/buccaneermethodology/bm-review-heuristics/tree/v1.0.0/review-heuristics) 安装 `review-heuristics`。在下一轮对话中用 `$review-heuristics` 加上材料和操作权限发起审查。若当前客户端的技能列表尚未刷新，重启 Codex 后再试。

> 请用 $review-heuristics 审查这个设计。导入名单时，系统先替换名单，再依次给每人发一封通知。任意一人发送失败，页面都提示整批失败并允许重试。每人最多应收到一封。只做设计审查，不执行发送。

一份有用的回答应指出怎样只让第二位收件人失败、如何与正常批次比较，以及哪些投递记录或去重措施可以排除重复通知。只有设计材料时，结论应限于设计。该技能不自动执行操作、修复问题或签发验收。

## 安装与核验

初次安装可在 macOS 或 Linux 终端运行下面的命令。它会克隆固定版本并校验，再用 Codex 自带的安装器按对应提交装到当前用户的技能目录。需要 Git、Python 3.9 或更高版本，以及已安装的 Codex。安装器遇到同名目录会停止。

```sh
(
set -eu
git clone --branch v1.0.0 --depth 1 https://github.com/buccaneermethodology/bm-review-heuristics.git
cd bm-review-heuristics
python3 -B verify.py --expect-tree-sha256 3c7fba15c123202b582edef06edf18b573e2ca668f9cb042b32b56e8b0783970
revision=$(git rev-parse HEAD)
home_dir=${CODEX_HOME:-$HOME/.codex}
python3 -B "$home_dir/skills/.system/skill-installer/scripts/install-skill-from-github.py" \
  --repo buccaneermethodology/bm-review-heuristics --path review-heuristics --ref "$revision"
python3 -B verify.py --skill-dir "$home_dir/skills/review-heuristics"
)
```

只想在临时目录试装时，给安装命令加上 `--dest "$work/skills"`，其中 `work` 先用 `work=$(mktemp -d)` 创建。最后一行的检查路径相应改为 `"$work/skills/review-heuristics"`。临时目录不会自动成为全局入口。

[清单](manifest.json)逐个记录技能文件大小与摘要。[核验脚本](verify.py)只使用 Python 标准库，检查文件、目录、引用和订单金额。另有可信的目录摘要时，可加 `--expect-tree-sha256` 和该值。算法见[包身份](review-heuristics/identity.json)。这些检查能发现文件变化，无法替代来源确认或实际审查试验。

### 离线安装、升级与回退

1. 从[发行页](https://github.com/buccaneermethodology/bm-review-heuristics/releases/tag/v1.0.0)下载 `bm-review-heuristics-1.0.0.zip`、`manifest.json` 和 `SHA256SUMS`。在同一目录执行 `shasum -a 256 -c SHA256SUMS`，两项都通过后解压到新目录。在解压目录执行 `python3 -B verify.py`。
2. 只将其中完整的 `review-heuristics/` 放入 `$CODEX_HOME/skills/`，默认是 `~/.codex/skills/`。保留外层的许可与校验材料。安装后用上面的 `--skill-dir` 命令检查安装目录。
3. 升级时先核验新包。等使用旧版的任务结束，将旧目录完整移到技能搜索范围之外并记下版本，再放入新版，不要混合覆盖。回退时先移走新版，放回保留的旧目录，使用旧版随附的清单和校验脚本检查。

当前[包版本](VERSION)为 `1.0.0`，调用约定为 `v1`。版本固定的任务应核对各自要求的目录摘要。升级全局安装不会自动修改项目的版本锁。

## 贡献与许可

欢迎在 [Issues](https://github.com/buccaneermethodology/bm-review-heuristics/issues) 提供已去除敏感内容的最小案例。写清用户承诺、操作顺序、正常对照和实际观察，也可以附上让原判断不成立的保护措施。修订经维护者验证后随版本同步。

公开内容按 [MIT 许可证](LICENSE) 分发。可使用、修改及再分发，分发副本或实质性部分时请一并保留版权和许可声明。
