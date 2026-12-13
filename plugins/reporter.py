from docx import Document

try:
    import __builtin__ as bi
except ImportError:
    import builtins as bi


class ReportGenerator:

    def __init__(self):
        pass

    def newdoc(self):
        bi.document = Document()

    def addtitle(self, title):
        bi.document.add_heading(title, 0)

    def writepara(self, paragraph):
        bi.document.add_paragraph(paragraph)

    def addheader(self, header, level):
        bi.document.add_heading(header, level=level)

    def addquote(self, quote):
        bi.document.add_paragraph(quote, style='Intense Quote')

    def unorderedlist(self, data):
        bi.document.add_paragraph(data, style='List Bullet')

    def unorderedlevel(self, data):
        bi.document.add_paragraph(data, style='List Bullet 2')

    def orderedlist(self, data):
        bi.document.add_paragraph(data, style='List Number')

    def addimg(self, imglocation):
        bi.document.add_picture(imglocation)

    def addtable(self, data, rows, cols):
        """Render a Qty/Id/Desc table; rows includes the header."""
        if rows < 1 or cols < 3:
            raise ValueError("Table requires at least one row and three columns.")
        # Validate records before mutating the document.
        records = [tuple(record) for record in data]
        if any(len(record) != 3 for record in records):
            raise ValueError("Each table record must contain Qty, Id and Desc.")
        table = bi.document.add_table(rows=max(rows, len(records) + 1), cols=cols)
        for cell, title in zip(table.rows[0].cells, ("Qty", "Id", "Desc")):
            cell.text = title
        for index, record in enumerate(records, start=1):
            for cell, value in zip(table.rows[index].cells, record):
                cell.text = "" if value is None else str(value)

    def addlinebrk(self):
        bi.document.add_page_break()

    def savefile(self, filename):
        bi.document.save(filename)
