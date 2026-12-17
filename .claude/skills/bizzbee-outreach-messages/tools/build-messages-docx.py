"""Build an Outreach Messages .docx in the BizzBee house format (template: latest Defenssive messages doc).

    python build-messages-docx.py <input.txt> <output.docx> [template.docx]

Markup, one paragraph per line:
  T text        title
  H1..H4 text   headings (H2 sections, H3 ICP, H4 follow-up / email)
  P text        normal paragraph (**bold** allowed)
  B text        bold line (ICP list in Target Audience)
  L text        track / version label (bold italic blue)
  D text        "Direct version" style label (bold italic)
  I text        invitation option (bulleted, italic)
  M text        LinkedIn message (italic, in the blue-lined box)
  EH label | subject   email header line inside the email box
  E text        email line inside the box (blank E = nothing)
  R text        response suggestion (small grey italic)
  RH text       "Response suggestion:" header line; RB text = one suggestion as a grey italic bullet
Optional 3rd argument: a template .docx, e.g. the client's previous messages doc after Natasha's edits,
so her formatting (bullets, spacing) carries over.
Placeholders in square brackets ([First Name]) are set in bold orange, as in the house docs.
"""
import copy, os, re, sys
import docx
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "messages-template.docx")
ORANGE, BLUE, GREY = RGBColor(0xFF, 0x99, 0x00), RGBColor(0x1F, 0x49, 0x7D), RGBColor(0x40, 0x40, 0x40)


def find(doc, *preds):
    """First paragraph matching any predicate (tried in order); None if none match."""
    for pred in preds:
        p = next((p for p in doc.paragraphs if pred(p)), None)
        if p is not None:
            return p
    return None


def _is_bullet(p):
    return p._p.pPr is not None and p._p.pPr.numPr is not None


def main(src, out, template=TEMPLATE):
    # The template can also be a previous messages doc Natasha edited (keeps her formatting).
    doc = docx.Document(template)
    ps = doc.paragraphs
    labels = {"IT track", "Estimators", "Estimating track", "Leadership track", "Both tracks"}
    rh = find(doc, lambda p: p.text.strip().rstrip(":") == "Response suggestion")
    rb = None
    if rh is not None:   # her layout (15 Oct 2026): "Response suggestion:" line + grey italic bullets
        k = next(i for i, p in enumerate(ps) if p._p is rh._p)
        after = ps[k + 1:]
        rb = next((p for p in after if _is_bullet(p) and p.text.strip()), None)
    # sample paragraphs whose paragraph properties we copy
    sample = {
        "I": find(doc, lambda p: p.text.startswith("Hey [First Name], let"), lambda p: p.text.strip() == "Blank Invitation"),
        "M": find(doc, lambda p: p.text.startswith("Thanks for connecting"),
                  lambda p: p.text.startswith("Hey [First Name], thanks for connecting")),   # messages docs whose openers start with "Hey" (Nicholas 1.1, 9 Dec 2026)
        "E": find(doc, lambda p: p.text.startswith("Tried reaching out"), lambda p: p.text.strip() == "Hi [First Name],"),
        "L": find(doc, lambda p: p.text.strip() in labels),
        "R": find(doc, lambda p: p.text.startswith("Response suggestion")),
        "RH": rh,
        "RB": rb,
    }
    ppr = {k: copy.deepcopy(v._p.pPr) for k, v in sample.items() if v is not None}
    body = doc.element.body
    for el in list(body):
        if el.tag != qn("w:sectPr"):
            body.remove(el)

    names = {s.name for s in doc.styles}

    def para(style=None, kind=None):
        if style and style not in names:   # Word re-saves "normal" as "Normal"
            style = next((n for n in names if n and n.lower() == style.lower()), None)
        p = doc.add_paragraph(style=style)
        if kind in ppr and ppr[kind] is not None:
            p._p.insert(0, copy.deepcopy(ppr[kind]))
        return p

    def runs(p, text, italic=False, bold=False, color=None, size=None, placeholders=True):
        parts = re.split(r"(\*\*.+?\*\*|\[[^\]]+\])", text)
        for part in parts:
            if not part:
                continue
            b, c, t = bold, color, part
            if part.startswith("**") and part.endswith("**"):
                b, t = True, part[2:-2]
            elif placeholders and part.startswith("[") and part.endswith("]"):
                b, c = True, ORANGE
            r = p.add_run(t)
            r.bold, r.italic = b or None, italic or None
            if c:
                r.font.color.rgb = c
            if size:
                r.font.size = Pt(size)

    last_tag, email = None, None
    for line in open(src, encoding="utf-8"):
        line = line.rstrip("\n")
        if not line.strip():
            continue
        tag, _, text = line.partition(" ")
        if tag == "T":
            runs(para("Title"), text, placeholders=False)
        elif tag in ("H1", "H2", "H3", "H4"):
            runs(para("Heading " + tag[1]), text, placeholders=False)
        elif tag == "P":
            runs(para("normal"), text, placeholders=False)
        elif tag == "B":
            runs(para("normal"), text, bold=True, placeholders=False)
        elif tag == "BU":   # plain bullet point in normal text (Natasha, 26 Nov 2026: lists as bullets); **bold** allowed
            runs(para("normal", "RB" if "RB" in ppr else "I"), text, placeholders=False)
        elif tag == "L":
            runs(para("normal", "L"), text, bold=True, italic=True, color=BLUE, placeholders=False)
        elif tag == "D":
            runs(para("normal", "L"), text, bold=True, italic=True, placeholders=False)
        elif tag == "I":
            runs(para("normal", "I"), text, italic=True)
        elif tag == "M":
            runs(para("normal", "M"), text, italic=True)
        elif tag == "EH":   # emails are plain italic text, no box (Natasha, 9 Oct 2026)
            label, _, subject = text.partition("|")
            p = para("normal")
            p.paragraph_format.space_before = Pt(12)
            runs(p, label.strip(), italic=True, bold=True, placeholders=False)
            # subject on its own line under the label (Natasha, 19 Oct 2026)
            p = para("normal")
            p.paragraph_format.space_before = Pt(12)
            runs(p, "Subject: " + subject.strip(), italic=True)
        elif tag == "E":
            runs(para("normal"), text, italic=True)
        elif tag == "R":
            runs(para("normal", "R"), text, italic=True, color=GREY, size=11, placeholders=False)
        elif tag == "RH":   # "Response suggestion:" header line (Natasha's layout, 15 Oct 2026)
            runs(para("normal", "RH" if "RH" in ppr else "R"), text, italic=True, color=GREY, size=11, placeholders=False)
        elif tag == "RB":   # one response suggestion as a grey italic bullet under the header
            kind = "RB" if "RB" in ppr else "I"
            runs(para("normal", kind), text, italic=True, color=GREY, size=11, placeholders=False)
        else:
            raise SystemExit(f"Unknown tag: {line[:40]}")
        last_tag = tag
    doc.save(out)
    print("saved", out)


if __name__ == "__main__":
    main(*sys.argv[1:])
