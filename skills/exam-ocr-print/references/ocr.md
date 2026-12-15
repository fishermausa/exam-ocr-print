# 局部识别

在临时目录中将 S 设为本技能的 scripts 目录，SOURCE 设为源文件。使用 PyMuPDF、Pillow 和 macOS Vision。

仅处理需要识别的页。先用低清预览确定方向和栏缝，再处理所需页或栏。按页指定的栏缝是旋转后从左量起的宽度比例，分号分隔各页，只有一组则各页通用。以下角度和分栏只作示例。每次更换分栏方式用新目录，防止旧栏混入。

~~~sh
python3 "$S/prepare.py" "$SOURCE" preview --dpi 85 --page 1
python3 "$S/prepare.py" "$SOURCE" scans --page 1 --rotate 90 --cuts '.35,.66'
swift "$S/recognize.swift" scans/p*-c*.png
~~~

只有疑难处再跑另一语言顺序。传入疑难栏或已裁好的局部图，以下用第一栏示例。

~~~sh
OCR_LANGS=zh-Hans,en-US OCR_TAG=zh swift "$S/recognize.swift" scans/p001-c01.png
~~~

旋转为逆时针度数。各页方向不同可用 --page 2 单独处理。单栏省略 --cuts 并传 scans/page-*.png。默认每侧多保留页宽的 0.7%。每个 PNG 旁的 .ocr.txt 和 .zh.txt 仅作候选，相应 JSON 带置信度、备选、左下角为原点的归一化矩形。默认关闭语言自动修正。需要比较时用新的 OCR_TAG 配合 OCR_CORRECT=1。图片过暗或识别漏行时，直接逐栏看原图，不要从候选转录中删去没识别到的内容。
