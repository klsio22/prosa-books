"""Small book files made by the tests: never a real book in the repository."""

import io
import zipfile
from collections.abc import Sequence


def _escape(text: str) -> bytes:
    raw = text.encode("cp1252", "replace")
    return raw.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")


def make_pdf(
    pages: Sequence[Sequence[str]],
    outline: Sequence[tuple[str, int]] = (),
    title: str = "",
    author: str = "",
) -> bytes:
    """A PDF with a text layer: one list of lines per page (leading spaces indent the line).

    outline: (title, page from 1) entries, all at the top level.
    """
    objects: list[bytes] = [b""] * 5
    page_ids = []
    for lines in pages:
        body = []
        for i, line in enumerate(lines):
            if line.strip():
                x = 60 + 6 * (len(line) - len(line.lstrip()))
                body.append(b"BT /F1 11 Tf %d %d Td (%s) Tj ET" % (x, 780 - 15 * i, _escape(line.strip())))
        stream = b"\n".join(body)
        objects.append(b"<< /Length %d >>\nstream\n%s\nendstream" % (len(stream), stream))
        objects.append(
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents %d 0 R"
            b" /Resources << /Font << /F1 3 0 R >> >> >>" % len(objects)
        )
        page_ids.append(len(objects))
    objects[0] = b"<< /Type /Catalog /Pages 2 0 R%s >>" % (b" /Outlines 4 0 R" if outline else b"")
    kids = b" ".join(b"%d 0 R" % i for i in page_ids)
    objects[1] = b"<< /Type /Pages /Count %d /Kids [%s] >>" % (len(page_ids), kids)
    objects[2] = b"<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >>"
    first = len(objects) + 1
    objects[3] = b"<< /Type /Outlines /First %d 0 R /Last %d 0 R /Count %d >>" % (
        first,
        first + len(outline) - 1,
        len(outline),
    )
    objects[4] = b"<< /Title (%s) /Author (%s) >>" % (_escape(title), _escape(author))
    for i, (name, page) in enumerate(outline):
        links = b" /Prev %d 0 R" % (first + i - 1) if i else b""
        links += b" /Next %d 0 R" % (first + i + 1) if i < len(outline) - 1 else b""
        objects.append(
            b"<< /Title (%s) /Parent 4 0 R /Dest [%d 0 R /Fit]%s >>"
            % (_escape(name), page_ids[page - 1], links)
        )
    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offsets = []
    for i, obj in enumerate(objects, 1):
        offsets.append(out.tell())
        out.write(b"%d 0 obj\n%s\nendobj\n" % (i, obj))
    xref = out.tell()
    out.write(b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1))
    out.writelines(b"%010d 00000 n \n" % o for o in offsets)
    out.write(
        b"trailer << /Size %d /Root 1 0 R /Info 5 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, xref)
    )
    return out.getvalue()


def make_epub(
    documents: Sequence[tuple[str, str]],
    nav: str | None = None,
    ncx: str | None = None,
    title: str = "Livro de teste",
    author: str = "Autora",
    extra: dict[str, bytes] | None = None,
    cover: bytes | None = None,
) -> bytes:
    """An EPUB with these (name, body html) documents in reading order, under OEBPS/."""
    manifest = [
        f'<item id="d{i}" href="{name}" media-type="application/xhtml+xml"/>'
        for i, (name, _) in enumerate(documents)
    ]
    spine = "".join(f'<itemref idref="d{i}"/>' for i in range(len(documents)))
    if nav is not None:
        manifest.append(
            '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>'
        )
    if ncx is not None:
        manifest.append('<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>')
    if cover is not None:
        manifest.append('<item id="c" href="cover.png" media-type="image/png" properties="cover-image"/>')
    opf = (
        '<?xml version="1.0"?><package xmlns="http://www.idpf.org/2007/opf" version="3.0"><metadata'
        f' xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>{title}</dc:title>'
        f"<dc:creator>{author}</dc:creator></metadata><manifest>{''.join(manifest)}</manifest>"
        f'<spine toc="ncx">{spine}</spine></package>'
    )
    container = (
        '<?xml version="1.0"?><container xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
        '<rootfiles><rootfile full-path="OEBPS/content.opf"'
        ' media-type="application/oebps-package+xml"/></rootfiles></container>'
    )
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("mimetype", "application/epub+zip", zipfile.ZIP_STORED)
        z.writestr("META-INF/container.xml", container)
        z.writestr("OEBPS/content.opf", opf)
        for name, body in documents:
            z.writestr(
                f"OEBPS/{name}",
                f'<html xmlns="http://www.w3.org/1999/xhtml"><head><title>x</title></head><body>{body}</body></html>',
            )
        if nav is not None:
            z.writestr(
                "OEBPS/nav.xhtml",
                '<html xmlns:epub="http://www.idpf.org/2007/ops"><body>'
                f'<nav epub:type="toc"><ol>{nav}</ol></nav></body></html>',
            )
        if ncx is not None:
            z.writestr(
                "OEBPS/toc.ncx",
                f'<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/"><navMap>{ncx}</navMap></ncx>',
            )
        if cover is not None:
            z.writestr("OEBPS/cover.png", cover)
        for name, data in (extra or {}).items():
            z.writestr(name, data)
    return out.getvalue()
