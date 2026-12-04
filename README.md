# 女频网文风格仿写 Skill（webnovel-style-imitation）

一个面向**女频网文**（现代言情、古言、种田甜宠、虐恋追妻、女主悬疑）的风格分析与仿写工作流。
它把"这本书为什么好读"拆成可测的数字和可执行的手法，再按这套手法写新内容。

> 本仓库**不含任何小说原文**，只有方法、脚本和统计数字。

## 它能做什么

1. **清洗与统计：** 读入小说 txt（自动识别 UTF-8 / UTF-16 / GBK），去掉平台噪音，输出章长、段长、对话占比、句长、标点习惯、章末类型、标志词频率等数字。
2. **风格档案：** 提供档案模板和十个分析维度，帮你把一位作者的写法写成"可操作的指令"，而不是"节奏明快"这类形容词。
3. **女频基线：** 基于 7 部女频样本的统计区间，用来判断某个特征是"女频通用写法"还是"作者个人招牌"。
4. **仿写流程：** 先列场景节拍，再逐场景按档案写作，写完自检。
5. **查重：** 检查仿写草稿与样本原文有没有连续相同的片段，避免照搬。

## 目录结构

```
webnovel-style-imitation/
├── SKILL.md                         # 技能主文件：触发条件、原则、工作流
├── README.md
├── LICENSE
├── scripts/
│   ├── common.py                    # 编码识别、噪音清洗、章节切分
│   ├── analyze_style.py             # 风格统计
│   └── check_overlap.py             # 仿写查重
├── references/
│   ├── analysis-dimensions.md       # 十个分析维度
│   ├── genre-baseline-female.md     # 女频共性基线与风格旋钮
│   ├── style-profile-template.md    # 风格档案模板
│   └── self-check.md                # 自检清单与常见失误
└── examples/
    └── example-profile.md           # 一份填好的档案示例
```

## 安装

- **Claude（网页或桌面端）：** 在技能（Skills）设置里上传打包好的 `.skill` 文件，或把本文件夹压缩成 zip 上传。
- **Claude Code：** 把整个文件夹放进 `~/.claude/skills/` 下即可。

脚本只依赖 Python 3 标准库，无需安装额外的包。

## 使用示例

对 Claude 说：

> 这是我的一部小说前 10 章，帮我分析写作风格，生成风格档案。

> 按这份风格档案，把下面这个大纲写成第一章，约 2000 字。

> 帮我检查这段仿写有没有和样本重复。

## 脚本用法

```bash
# 统计一本书
python scripts/analyze_style.py book.txt

# 多本对照，输出对照表和 JSON
python scripts/analyze_style.py a.txt b.txt --md report.md --json out/

# 指定主要人名；去掉固定的章末署名
python scripts/analyze_style.py book.txt --names 甲,乙 --strip-regex "某某作者求票！?"

# 查重：草稿 vs 样本
python scripts/check_overlap.py draft.txt sample1.txt sample2.txt
```

`check_overlap.py` 在发现连续重合片段时返回退出码 1，可以直接放进自己的检查流程里。

## 基线是怎么来的

`references/genre-baseline-female.md` 里的数字，全部由 `scripts/analyze_style.py` 对 7 部女频网文统计得出，样本匿名为 A–G，只保留类型和体量。你可以用同样的脚本跑自己的样本，扩充或替换基线。

## 版权与合规

- 请只使用你拥有合法使用权的文本：自己的作品、公有领域作品或已获授权的作品。
- 风格本身一般不受保护，但具体的文字表达、情节、人物设定受保护。仿写成品请不要照搬原作句子、人名和标志性桥段。
- 请不要把仿写成品冒用他人署名发布。
- 档案里的示例请自拟，或只引用极短的片段（不超过 20 字）。

## 路线图

- [ ] 补充男频（玄幻、都市、系统流等）基线
- [ ] 增加更多女频子类的样本（宅斗、娱乐圈、年代文等）
- [ ] 增加"风格相似度自评"脚本
- [ ] 英文说明

## 许可证

MIT，详见 [LICENSE](LICENSE)。
