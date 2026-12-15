# 本机操作与校对稿

在本次任务临时目录执行。S 指向本技能的 scripts 目录。先检查解释器，常规 Python 需 PyMuPDF 和 Pillow，排版解释器需 ReportLab。下列路径适合这台 Mac。其他环境可改用已安装的等效工具。排版示例依赖 macOS Times New Roman、宋体和黑体。

~~~sh
S="${CODEX_HOME:-$HOME/.codex}/skills/exam-ocr-print/scripts"
RP="$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3"
python3 -c "import pymupdf, PIL"
"$RP" -c "import reportlab"
~~~

## 组织校对稿

下面是完整的最小示例。pages 依次嵌套页、栏、按阅读顺序排列的块。每页可以不同栏数。expected 独立来自原图，numbers 按出现顺序列出题号，options 为所有选项的总数，blanks 统计下划线处数，不含选择题括号。

~~~json
{
  "title":"七年级英语练习",
  "paper":"A4",
  "landscape":false,
  "size":11.8,
  "expected":{"numbers":[1,2,3],"options":3,"blanks":3},
  "pages":[[[
    {"heading":"一、单项选择","size":13},
    {"n":1,"text":"She _ to school.","options":["go","goes","going"]},
    {"heading":"二、根据提示填空","size":13},
    {"text":"It is 2._{80}（蓝色的）. It 3._ (be) here.","leading":18,"indent":14}
  ]]]
}
~~~

- 可选 A3、A4，landscape 为 true 时横向。每题独立放入一栏，换栏只移动整个块。题干用 n 和 text，选项不用写 A. 等标签。对话换行用 JSON 的 \n。
- 每处作答用单个 _，可用 _{120} 指定约 120 磅的横线。短文空格在正文写作 12._，不要另写 n。块可指定 size、leading、blank 和 indent，单位为磅。底线能随文字复制。
- 词库可写 {"bank":["fit","match","choose"]}。表格可写 {"table":[["项目","要点"],["学习","制订计划"]],"widths":[1,3],"size":10}，widths 为相对列宽，格内用 \n 手动断行。
- 模板适用于以英文为主、含中文提示的普通试卷。手工指定题块分栏，不会自动分页。复杂题型、页眉、答题标记、图表、跨行单元格或非标准编号，在临时目录复制脚本并适配，避免丢失内容。不要修改已安装脚本来保存单张卷的特例。

## 生成与验证

~~~sh
"$RP" "$S/typeset.py" reviewed.json draft-01.pdf
python3 "$S/verify.py" reviewed.json draft-01.pdf --preview proof-01
~~~

排版拒绝覆盖已有文件，修订用新文件名。栏高、词库、表格、标题超限会报错，移动题块或调整内容间距。分开检查字形、空格长短和栏底的视觉效果。验证器按模板正文区域和 PDF 内容流次序比对，忽略间距与横线长度，检查纸型、页数、题号清单、选项数、填空数、文字颜色、矢量颜色和文字页边距。默认要求无位图。自定义布局可用 --questions-only 按顺序查找题块、短文和词库，此模式允许插图且跳过标题块和表格，须另核这些内容及是否多印。自定义版心或阅读顺序不同时相应调整验证器。交付前逐页看预览并试选中英文。
