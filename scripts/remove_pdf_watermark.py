from pathlib import Path
import re
import sys

from pypdf import PdfReader, PdfWriter
from pypdf.generic import DecodedStreamObject, NameObject


def remove_watermark_blocks(input_pdf: Path, output_pdf: Path) -> None:
    reader = PdfReader(str(input_pdf))
    writer = PdfWriter()

    pattern = re.compile(
        rb"/Artifact\s*<<[^>]*?/Subtype\s*/Watermark[^>]*?>>\s*BDC\s*"
        rb"q\s*.*?\s*Q\s*EMC",
        re.DOTALL,
    )

    removed = 0
    for page in reader.pages:
        contents = page.get_contents()
        if contents is not None:
            data = contents.get_data()
            cleaned, count = pattern.subn(b"", data)
            removed += count
            if count:
                stream = DecodedStreamObject()
                stream.set_data(cleaned)
                page[NameObject("/Contents")] = stream
        writer.add_page(page)

    if removed == 0:
        raise RuntimeError("No /Subtype/Watermark content blocks were found.")

    output_pdf.parent.mkdir(parents=True, exist_ok=True)
    with output_pdf.open("wb") as fh:
        writer.write(fh)

    print(f"Removed {removed} watermark block(s).")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: remove_pdf_watermark.py INPUT.pdf OUTPUT.pdf")
    remove_watermark_blocks(Path(sys.argv[1]), Path(sys.argv[2]))
