# 试卷识别与打印排版 · exam-ocr-print

一款面向 **Codex** 的试卷还原技能。把扫描卷、手机拍照或已有文字层的 PDF 整理成白底黑字、可搜索、可复制的打印版。适合中英混排、选择题、短文填空和多栏英语试卷。

**核心能力是辨认模糊印刷文字，同时保留学生需要作答的空格。** 例如，上文出现了 Michael，后文的 Mich□el 可结合笔画和指代还原。遇到 “one of ___ festivals” 时，即使能推断答案，也会保留横线。若几种读法都可能成立且会影响答案，技能会标明疑点供复核。

## 使用示例

安装后，在 Codex 中附上试卷，输入以下任一请求。

> 用 $exam-ocr-print 还原这份初一英语试卷。模糊处结合上下文和选项补全，保留答题空格，排成两页 A3 横向黑白文字版 PDF。

> 只去掉试卷底色和杂点，保留原版面和图片。

> 只提取文字，严格按原文转录。无法确定的字请标出，不要推补。

## 安装

在已安装 Codex 的 Mac 上，可直接向 Codex 提出请求。

> 请从 https://github.com/fishermausa/exam-ocr-print 安装 skills/exam-ocr-print 目录中的技能，检查本机依赖。

也可以在终端手动安装。已有同名技能时请先核对本地修改，下面的命令会跳过已有目录。

~~~sh
git clone https://github.com/fishermausa/exam-ocr-print.git
cd exam-ocr-print
dest="${CODEX_HOME:-$HOME/.codex}/skills"
mkdir -p "$dest"
if [ ! -e "$dest/exam-ocr-print" ]; then
  cp -R skills/exam-ocr-print "$dest/"
fi
~~~

重新打开 Codex 后，可用 `$exam-ocr-print` 调用。技能指令负责推断和校对，辅助脚本分别处理文字检查、图像分栏、OCR、排版和验收。

## 运行环境

- **macOS**。本地 OCR 使用 Swift 和 Apple Vision，需要可用的 Swift 工具链。默认排版依赖本机的 Times New Roman、宋体和黑体。其他系统需替换识别工具和字体路径。
- **Python 3**。检查与切图使用 PyMuPDF、Pillow，排版使用 ReportLab。若现有环境已具备这些依赖，可以直接使用。需要独立环境时，在仓库目录执行下列命令，并让 Codex 使用生成的虚拟环境解释器。

~~~sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -c "import pymupdf, PIL, reportlab"
swift --version
~~~

## 处理方式与范围

| 阶段 | 处理方式 |
| --- | --- |
| 检查原件 | 逐页区分可用文字、图文混排与扫描页，优先复用已有文字 |
| 识别 | 按需分栏，只对模糊或冲突区域做第二次识别 |
| 校对 | 结合笔画、年级、上下文、题型和选项判断，保留干扰项与考点 |
| 排版 | 支持 A3、A4 和多栏布局。复杂图表、公式和特殊题型需要单独适配 |
| 验收 | 比对校对稿、题号、选项与空格数量，检查纸型并逐页查看打印预览 |

自动校验只能证明导出文字与校对稿是否一致。正式考试前，请重点复核推补内容、数字、否定词和原题图表。

辅助脚本在本机处理文件。使用 Codex 判断模糊文字时，相关内容可能进入模型上下文。请先处理姓名、学号等个人信息，将原卷和识别缓存放在仓库外。

[技能指令](skills/exam-ocr-print/SKILL.md) · [局部识别](skills/exam-ocr-print/references/ocr.md) · [排版与验证](skills/exam-ocr-print/references/workflow.md)
