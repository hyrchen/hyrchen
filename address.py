# pip install pymupdf

import os
import fitz

PDF_PATH = r""

old_lines = [
    "",
    "",
    ""
]

new_address = [
    "",
    "",
    ""
]


def normalize_text(s: str) -> str:
    return " ".join(s.split()).lower()


def main():
    if not PDF_PATH:
        print("请先填写 PDF_PATH。")
        return
    if not os.path.isfile(PDF_PATH):
        print(f"找不到文件：{PDF_PATH}")
        return

    base, ext = os.path.splitext(PDF_PATH)
    output_path = f"{base}_modified{ext}"

    old_norm = [normalize_text(x) for x in old_lines]
    old_norm_set = set(old_norm)

    doc = fitz.open(PDF_PATH)
    modified_pages = 0

    for page_index, page in enumerate(doc):
        all_lines = []
        line_infos = []

        text_dict = page.get_text("dict")

        for b in text_dict.get("blocks", []):
            if "lines" not in b:
                continue

            for l in b["lines"]:
                spans = l.get("spans", [])
                if not spans:
                    continue

                text = "".join(s.get("text", "") for s in spans).strip()
                if not text:
                    continue

                norm_text = normalize_text(text)
                span = spans[0]
                info = {
                    "text": text,
                    "norm": norm_text,
                    "bbox": fitz.Rect(l["bbox"]),
                    "x": span["origin"][0],
                    "y": span["origin"][1],
                    "size": span["size"],
                }

                all_lines.append(info)

                if norm_text in old_norm_set:
                    line_infos.append(info)

        matched_norms = {item["norm"] for item in line_infos}
        if not all(n in matched_norms for n in old_norm):
            continue

        line_infos.sort(key=lambda item: item["y"])

        first_addr_y = line_infos[0]["y"]
        above_lines = [l for l in all_lines if l["y"] < first_addr_y]

        prev_bottom = 0.0
        if above_lines:
            prev_line = max(above_lines, key=lambda l: l["y"])
            prev_bottom = prev_line["bbox"].y1

        for idx, item in enumerate(line_infos):
            bbox = item["bbox"]

            if idx == 0:
                top = bbox.y0 + 0.5
                if prev_bottom > 0:
                    top = max(top, prev_bottom + 0.2)
            else:
                top = bbox.y0 - 0.5

            rect = fitz.Rect(
                bbox.x0 - 1.0,
                top,
                bbox.x1 + 2.0,
                bbox.y1 + 1.0
            )
            page.add_redact_annot(rect, fill=(1, 1, 1))

        page.apply_redactions()

        start_x = line_infos[0]["x"]
        start_y = line_infos[0]["y"]
        font_size = line_infos[0]["size"]

        original_line_height = line_infos[1]["y"] - line_infos[0]["y"]

        for i, line in enumerate(new_address):
            page.insert_text(
                fitz.Point(start_x, start_y + i * original_line_height),
                line,
                fontsize=font_size,
                fontname="helv",
                color=(0, 0, 0)
            )

        modified_pages += 1
        print(f"第 {page_index + 1} 页地址已替换成功。")

    if modified_pages > 0:
        doc.save(output_path, garbage=4, deflate=True)
        print(f"全部完成！共修改了 {modified_pages} 页，已保存为：{output_path}")
    else:
        print("未在任何页面中找到匹配的旧地址。")

    doc.close()


if __name__ == "__main__":
    main()
