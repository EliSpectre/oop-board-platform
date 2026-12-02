第一阶段设计文档的XeLaTeX源文件

在此目录执行两次：
xelatex -interaction=nonstopmode -halt-on-error report.tex

依赖TeX Live、ctex、unicode-math等包，以及Windows上的宋体、黑体、Times New Roman、Consolas、Cambria Math字体。
图从../diagrams/目录载入；UML另附SVG和PlantUML源文件。
编译完成后将report.pdf复制到上一级并命名为设计文档.pdf。

现成PDF已经编译并逐页检查。首页的两个字段是原生PDF文本表单，可以直接用支持表单的PDF阅读器填入仓库与网盘链接后另存。
可选tools/fill_links.py使用pypdf填写表单，并验证保存后的字段值。
运行对战程序不依赖LaTeX或上述构建包。
