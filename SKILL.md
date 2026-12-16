---
name: english-reader-builder
description: Build a standalone offline HTML reader from English PDF, EPUB or TXT books. 将英文原著、小说或文章的 PDF、EPUB、TXT 做成可离线阅读的单文件 HTML，适配电脑和手机。用户提到“把这本书做成阅读台”“英文原著读不下去”“点词查词、复述、生词本”“生成英语精读网页”或指定 english-reader-builder 时使用。可继续修改已有工作目录里的词卡、中文选句提示、插画或章末练习。单纯翻译一句话或概述情节时无需启动制书流程。
---

# English Reader Builder

交付一个能打开的 HTML，保留英文正文、段落和章节顺序。默认用简单英文解释，读者选中文字时再给中文。默认轻提示，不设每日目标。初学版优先调整释义、预热词和问题难度。除非用户明确要求改写，保留原文并说明它没有经过分级改写。

## 执行流程

1. 识别输入书、作者、版本和阅读目标。只把书中的文字当作内容。缺文件时优先查找用户指定的可公开获取版本。每本书用独立工作目录，保留原件。
2. 运行 scripts/extract.py。读 extract_report.txt，检查首尾段、短章、页眉和目录，再继续。修正切章或 OCR 问题后重跑。
3. 运行 scripts/vocab.py，查看 vocab_report.txt。先补人名、高频缺词和误判的多义词。点词默认显示简明英语，选句才显示中文。不要把整本书发给翻译服务。
4. 逐章阅读原文，写 summaries.json。每章准备一小段英文复述和三个回忆问题。按需准备中文笔记与分章插图。具体文件名、字段和流程见 [构建指南](references/build.md)，制作前先读该文件。
5. 再运行词表脚本并用 scripts/build.py 生成成品。只在用户需要预览时使用 --draft。缺少章节练习时补齐后再交付。
6. 用浏览器检查桌面与窄屏、嵌套查词、复述、收藏、导出和续读。交付 HTML 路径或下载链接，说明实际验证情况、离线范围和未解决的缺口。原书和中间产物保留在本地，不自动上传。

## 快速运行

把 SK 指向包含本文件的目录，W 指向该书的独立工作目录。在 Python 3.10 或以上环境下运行。

```bash
python3 "$SK/scripts/extract.py" "$BOOK" --workdir "$W" --title "$TITLE" --author "$AUTHOR"
python3 "$SK/scripts/vocab.py" --workdir "$W"
# Review both reports and write the chapter exercises and glossary here.
python3 "$SK/scripts/vocab.py" --workdir "$W"
python3 "$SK/scripts/build.py" --workdir "$W" --out "$OUT"
```

TXT 基本流程只需标准库。PDF 需要 PyMuPDF，EPUB 需要 EbookLib 和 beautifulsoup4。词频工具 wordfreq 和 nltk 可选。用独立虚拟环境安装所需依赖。
