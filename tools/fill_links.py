"""上传后填写设计文档首页两个表单字段，生成最终PDF；可选依赖pypdf。"""
import argparse
from pathlib import Path
from urllib.parse import urlparse


def main():
    parser = argparse.ArgumentParser(description="填写仓库和视频链接；需要已安装pypdf")
    parser.add_argument("--repository", required=True, help="GitHub或清华GitLab真实仓库URL")
    parser.add_argument("--video", required=True, help="清华网盘分享URL，可加提取码")
    parser.add_argument("--output", type=Path, help="默认输出docs/设计文档_提交版.pdf")
    args = parser.parse_args()
    for value in [args.repository, args.video]:
        parsed = urlparse(value.split()[0])
        if parsed.scheme not in ("https", "http") or not parsed.netloc:
            parser.error("请填写有效的http或https链接")
    from pypdf import PdfReader, PdfWriter
    from pypdf.annotations import Link
    root = Path(__file__).resolve().parents[1]
    source = root/"docs/设计文档.pdf"
    output = args.output or root/"docs/设计文档_提交版.pdf"
    if output.resolve() == source.resolve():
        parser.error("请另存文件，保留原设计文档")
    reader = PdfReader(source)
    writer = PdfWriter()
    writer.clone_document_from_reader(reader)
    expected = {"repositoryurl": args.repository, "videourl": args.video}
    assert set(expected) <= set(writer.get_fields() or {})
    writer.update_page_form_field_values(writer.pages[0], expected, auto_regenerate=False)
    for reference in list(writer.pages[0].get("/Annots", [])):
        annotation = reference.get_object()
        name = str(annotation.get("/T", ""))
        if name in expected:
            writer.add_annotation(0, Link(rect=tuple(float(x) for x in annotation["/Rect"]),
                                          url=expected[name].split()[0], border=[0, 0, 0]))
    with output.open("wb") as stream:
        writer.write(stream)
    check = PdfReader(output).get_fields()
    assert all(str(check[name].get("/V")) == value for name, value in expected.items())
    print(f"已生成：{output}。提交前请用PDF阅读器确认两条链接的显示与分享权限。")


if __name__ == "__main__":
    main()
