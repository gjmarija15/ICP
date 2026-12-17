"""Give a messages doc the ICP-style title: centred, bold italic 24pt, grey line paragraph under it."""
import sys, copy
import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt
path, icp = sys.argv[1], sys.argv[2]
d = docx.Document(path)
t = d.paragraphs[0]
t.alignment = WD_ALIGN_PARAGRAPH.CENTER
t.paragraph_format.space_after = Pt(0)
for r in t.runs:
    r.bold = True; r.italic = True; r.font.size = Pt(24)
src = docx.Document(icp).paragraphs[1]._p  # the grey line paragraph
t._p.addnext(copy.deepcopy(src))
d.save(path)
print("title done")
