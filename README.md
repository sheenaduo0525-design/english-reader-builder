<div align="center">

# Leaf · 英文原著阅读台

**点开一个生词，读懂解释，再回到刚才那句话。**

An Agent Skill that turns English books into a single offline HTML reader.

[下载试读页](https://github.com/sheenaduo0525-design/english-reader-builder/raw/refs/heads/main/examples/Leaf.html) · [安装 Skill](#安装-skill) · [构建指南](references/build.md) · [English](#english)

</div>

<table>
<tr><td width="76%"><img src="examples/desktop.jpg" alt="电脑端，第一章原文中选中 prairies 后展开英文释义"></td><td width="24%"><img src="examples/phone.jpg" alt="手机端，从解释里点进 grass，随时返回上一张词卡"></td></tr>
</table>

读《绿野仙踪》第一段时，我在 **prairies** 这个词上停住了。如果解释里的 **grass** 也不认识，能不能就在原地接着查？

这就是 Leaf 的起点。它把 PDF、EPUB 或 TXT 做成一份可以在电脑和手机上打开的 HTML。读者不需要安装应用，也不用注册账号。

## 用一分钟试读

下载上方的试读页，用浏览器打开。示例收录了《绿野仙踪》第一章的前两段。

1. 点 **prairies**，再点解释里的 **grass**。用 **Back** 回到原词。点 **Hear** 听发音。
2. 点 **+ Word bank** 收藏原句。打开生词本，遮住释义复习，或导出 CSV。
3. 选中第一整句，连同句号一起选，看看中文笔记。切换 **Aa** 里的四档提示，找到合适的下划线密度。
4. 读到章末，用 **Say it back** 尝试复述。写下一句英文，再展开范文，看看漏掉了什么。

## 安装 Skill

将本仓库的根目录命名为 `english-reader-builder`，放入支持 Agent Skills 的工具的技能目录。确保下一层直接能看到 [SKILL.md](SKILL.md)。也可以用 Git 安装到个人技能目录。

```bash
git clone https://github.com/sheenaduo0525-design/english-reader-builder.git ~/.agents/skills/english-reader-builder
```

重新打开支持该目录的工具，附上一本可使用的英文书，然后输入下面这段话。

> 用 $english-reader-builder 把附件做成适合英语初学者的单文件阅读台。保留原文，给难词写简单英文解释，每章开头做预热，结尾给我三个复述问题和一段范文。帮我检查手机上的排版。

Skill 指导智能体逐章写释义和练习。Python 脚本负责切章、词典匹配、校验和打包。单独跑脚本不会调用大模型生成练习。

## 在本地运行

Python 3.10+ 即可构建示例。以下命令在仓库根目录运行。

```bash
python3 examples/demo.py
python3 -B -m unittest discover -s tests -v
```

第一条命令会在当前目录生成 `Leaf.html`。示例包含原文、人工校订的词条、句注、练习和章节插画映射。要制作自己的书，请读 [构建指南](references/build.md)。

| 任务 | 所需工具 |
| --- | --- |
| TXT、试读样例 | Python 标准库 |
| 带文字层的 PDF | PyMuPDF |
| EPUB | EbookLib、Beautiful Soup |
| 更精细的词频与词形判断 | wordfreq、NLTK |

可在虚拟环境运行 `python3 -m pip install -r requirements.txt` 安装所有可选依赖。扫描版 PDF 需要先做 OCR。

## 离线和隐私

- 正文、插画、词卡、句注和范文都在 HTML 内。朗读使用设备的英语语音，能否离线取决于设备。
- 生词、复述草稿和进度保存在当前浏览器，不跨设备同步。移动文件或清除浏览器数据前，请导出重要生词。
- 中文面板优先查本地笔记。仅当读者点击在线翻译按钮时，才会把选中的文字发给 Google。构建时使用 `--english-only` 可以关闭选区中文辅助。
- 词库可能缺词或给出不合语境的解释。用自己的 gloss.tsv 覆盖它们。原文没有自动降级改写。

## English

**Leaf** builds portable HTML readers for English learners. Tap a word, look up another word inside its definition, then return to the same sentence. Save vocabulary with context and compare your own chapter recap with a short example.

[Download the sample](https://github.com/sheenaduo0525-design/english-reader-builder/raw/refs/heads/main/examples/Leaf.html) and open it in a browser. To rebuild it, run `python3 examples/demo.py` with Python 3.10 or later. For a new book, install this folder as an Agent Skill and ask your agent to use `$english-reader-builder` with your file. The agent supplies chapter exercises and book-specific notes. The scripts work locally. Speech depends on your device. Online translation is opt-in per selection.

## 来源与致谢

- 试读节选自 L. Frank Baum 的 [The Wonderful Wizard of Oz](https://www.gutenberg.org/ebooks/55)。示例使用 AI 生成的场景插画。
- 释义数据来自 [Wordset](https://github.com/wordset/wordset-dictionary)，包含 WordNet 3.0 数据。音标来自 [ipa-dict](https://github.com/open-dict-data/ipa-dict)。完整署名和第三方数据许可见 [NOTICE](assets/NOTICE.txt)，生成的阅读台也内嵌了这些说明。
- 项目结构遵循 [Agent Skills 规范](https://agentskills.io/specification)。
