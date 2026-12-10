"""Build the synthetic evaluation corpus for ChatPDF.

The documents are fictional, so every answer and its page are known exactly.
They cover the cases ChatPDF claims to handle: multi-page text with headings,
tables, a scanned (image-only) page that needs OCR, and Arabic text.

    python eval/make_corpus.py          # writes eval/corpus/*.pdf
"""
from __future__ import annotations

import io
from pathlib import Path

import pymupdf
from fpdf import FPDF
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = Path(__file__).parent / "corpus"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


class Doc(FPDF):
    def __init__(self, title: str):
        super().__init__()
        self.add_font("dv", "", SANS)
        self.add_font("dv", "B", SANS_B)
        self.set_auto_page_break(True, 18)
        self.title_text = title

    def header(self):
        self.set_font("dv", "", 8)
        self.set_text_color(130)
        self.cell(0, 8, self.title_text, align="R")
        self.ln(12)
        self.set_text_color(0)

    def footer(self):
        self.set_y(-14)
        self.set_font("dv", "", 8)
        self.set_text_color(130)
        self.cell(0, 8, f"Page {self.page_no()}", align="C")
        self.set_text_color(0)

    def heading(self, text: str, size: int = 15):
        self.set_font("dv", "B", size)
        self.multi_cell(0, 8, text)
        self.ln(2)

    def para(self, text: str):
        self.set_font("dv", "", 10.5)
        self.multi_cell(0, 5.6, text)
        self.ln(3)

    def grid(self, rows: list[list[str]], widths: list[int]):
        self.set_font("dv", "", 10)
        with super().table(col_widths=widths, text_align="LEFT", line_height=7) as t:
            for row in rows:
                r = t.row()
                for c in row:
                    r.cell(c)
        self.ln(4)


def employee_handbook():
    d = Doc("Northwind Analytics · Employee Handbook 2025")
    d.add_page()
    d.heading("Employee Handbook 2025", 20)
    d.para("Welcome to Northwind Analytics. This handbook explains the policies that apply to every full-time "
        "employee. It is reviewed every January by the People Operations team.")
    d.heading("1. Working hours")
    d.para("Core working hours are 10:00 to 16:00 India Standard Time, Monday to Friday. Outside the core hours, "
        "employees may arrange their day flexibly as long as they work 40 hours per week. Overtime must be "
        "approved in advance by a team lead.")
    d.add_page()
    d.heading("2. Leave policy")
    d.para("Every employee receives 24 days of paid annual leave per calendar year. Up to 8 unused days can be "
        "carried forward into the next year; any remaining days lapse on 31 March.")
    d.para("Sick leave is separate from annual leave. Employees get 12 days of paid sick leave per year, and a "
        "medical certificate is required for absences longer than 3 consecutive days.")
    d.para("Parental leave is 26 weeks for the primary caregiver and 4 weeks for the secondary caregiver.")
    d.add_page()
    d.heading("3. Remote work")
    d.para("Employees may work remotely up to 3 days per week after completing their probation period of 90 days. "
        "Remote work from outside India requires written approval from the Head of People Operations and is "
        "limited to 30 days per year.")
    d.para("Northwind provides a one-time home office allowance of 15,000 rupees for a desk, chair or monitor.")
    d.add_page()
    d.heading("4. Expense claims")
    d.para("Business expenses must be submitted in the Finance portal within 30 days of the purchase, with a receipt. "
        "Claims above 25,000 rupees need approval from a director. Approved claims are reimbursed in the next "
        "monthly payroll.")
    d.para("Economy class is the default for flights shorter than 6 hours. The daily meal allowance during business "
        "travel is 1,800 rupees.")
    d.add_page()
    d.heading("5. Code of conduct")
    d.para("Concerns about harassment or misconduct can be reported confidentially to ethics@northwind.example or "
        "through the anonymous hotline. Every report is acknowledged within 2 working days.")
    d.para("Employees must complete the information security training within their first 14 days and repeat it "
        "every year.")
    return d


def price_list():
    d = Doc("Gizmo Electronics · Price List 2025")
    d.add_page()
    d.heading("Price List 2025", 20)
    d.para("All prices are in US dollars and exclude taxes. Prices are valid from 1 January 2025 until 31 December 2025.")
    d.grid([
        ["Product", "SKU", "Price (USD)", "In stock"],
        ["Gizmo Mini", "GZ-100", "$129.00", "42"],
        ["Gizmo Pro", "GZ-200", "$249.00", "15"],
        ["Gizmo Max", "GZ-300", "$399.00", "8"],
        ["Gizmo Dock", "GZ-410", "$59.00", "120"],
        ["Gizmo Pen", "GZ-520", "$34.50", "0"],
    ], [50, 30, 35, 30])
    d.add_page()
    d.heading("Shipping and returns")
    d.grid([
        ["Region", "Standard delivery", "Express delivery", "Express fee"],
        ["India", "4-6 days", "1-2 days", "$9.00"],
        ["Middle East", "6-9 days", "3 days", "$19.00"],
        ["Europe", "7-10 days", "3-4 days", "$24.00"],
    ], [40, 45, 45, 35])
    d.para("Unused products can be returned within 30 days for a full refund. Opened items are refunded at 85% of the "
        "price. The Gizmo Pen cannot be returned once opened.")
    return d


def solar_report():
    d = Doc("Sunridge Energy · Solar Farm Report 2024")
    d.add_page()
    d.heading("Solar Farm Annual Report 2024", 20)
    d.para("Sunridge Energy operates three solar farms in Rajasthan. This report summarises their performance for the "
        "calendar year 2024.")
    d.heading("Capacity")
    d.para("The total installed capacity reached 148 megawatts in 2024, up from 120 megawatts in 2023. The largest site, "
        "Bhadla East, accounts for 80 megawatts.")
    d.add_page()
    d.heading("Generation")
    d.para("The three farms generated 312 gigawatt-hours of electricity in 2024. The average capacity utilisation factor "
        "was 24.1 percent. The best month was April, with 34 gigawatt-hours.")
    d.para("Panel cleaning is done by waterless robots every 3 days, which reduced soiling losses to 1.9 percent.")
    d.add_page()
    d.heading("Outlook")
    d.para("A 50 megawatt battery storage system at Bhadla East is planned for commissioning in the third quarter of 2026. "
        "The project budget is 2,100 million rupees.")
    return d


def coastal_journal():
    d = Doc("Coastal Ecology Journal · Vol. 12")
    d.add_page()
    d.heading("Seagrass recovery in the Gulf of Mannar", 18)
    d.para("Abstract. We surveyed 18 seagrass meadows between 2019 and 2024. Total meadow area recovered by 27 percent "
        "after trawling was restricted in 2020. The dominant species was Cymodocea serrulata.")
    d.add_page()
    d.heading("Methods")
    d.para("Divers measured shoot density in 0.25 square metre quadrats at 412 sampling points. Water temperature was "
        "logged every 30 minutes. Dugong feeding trails were counted along 2 kilometre transects.")
    d.heading("Results")
    d.para("Mean shoot density rose from 310 to 455 shoots per square metre. Dugong feeding trails increased from 14 in "
        "2019 to 39 in 2024. Two meadows near Rameswaram showed no recovery because of sediment runoff.")
    return d


def scanned_invoice():
    W, H = 1240, 1754
    img = Image.new("L", (W, H), 250)
    g = ImageDraw.Draw(img)
    fb = ImageFont.truetype(SANS_B, 44)
    f = ImageFont.truetype(SANS, 30)
    g.text((90, 110), "TAX INVOICE", font=fb, fill=20)
    lines = [
        "Invoice number: 4471", "Invoice date: 14 March 2025", "Supplier: Bluepeak Office Supplies Pvt Ltd",
        "Billed to: Northwind Analytics", "", "Item                         Qty    Amount",
        "Ergonomic chair               6   Rs 54,000", "Standing desk                 2   Rs 38,400",
        "Monitor arm                   6   Rs  9,600", "", "Subtotal                         Rs 102,000",
        "GST 18%                          Rs  18,360", "Total due                        Rs 120,360", "",
        "Payment due within 15 days by bank transfer.",
    ]
    for i, t in enumerate(lines):
        g.text((90, 230 + i * 58), t, font=f, fill=25)
    img = img.rotate(0.6, fillcolor=250).filter(ImageFilter.GaussianBlur(0.6))
    buf = io.BytesIO()
    img.convert("RGB").save(buf, "JPEG", quality=70)
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)
    page.insert_image(page.rect, stream=buf.getvalue())
    return doc


def water_report_ar():
    d = Doc("تقرير الموارد المائية 2024")
    d.set_text_shaping(True)
    d.add_page()
    d.heading("تقرير الموارد المائية لعام 2024", 18)
    d.para("بلغ إجمالي هطول الأمطار في المنطقة 186 ملم خلال عام 2024، مقارنة بـ 142 ملم في عام 2023.")
    d.para("تبلغ السعة التخزينية لسد وادي النور 95 مليون متر مكعب، وقد امتلأ السد بنسبة 72 بالمئة في شهر فبراير.")
    d.add_page()
    d.heading("محطات التحلية")
    d.para("تنتج محطة الساحل الشرقي لتحلية المياه 410 آلاف متر مكعب يوميًا، وتغطي احتياجات 1.3 مليون نسمة.")
    d.para("تهدف الخطة الوطنية إلى خفض الفاقد في شبكات المياه إلى 12 بالمئة بحلول عام 2030.")
    return d


def warranty_scan_ar():
    W, H = 1240, 900
    img = Image.new("L", (W, H), 248)
    g = ImageDraw.Draw(img)
    import arabic_reshaper
    from bidi.algorithm import get_display
    f = ImageFont.truetype(SANS, 38)
    lines = ["شهادة ضمان", "المنتج: مكيف هواء طراز 900", "مدة الضمان: سنتان من تاريخ الشراء",
             "رقم الشهادة: 7730", "يشمل الضمان قطع الغيار والصيانة المجانية"]
    for i, t in enumerate(lines):
        s = get_display(arabic_reshaper.reshape(t))
        w = g.textlength(s, font=f)
        g.text((W - 90 - w, 120 + i * 120), s, font=f, fill=20)
    img = img.filter(ImageFilter.GaussianBlur(0.5))
    buf = io.BytesIO()
    img.convert("RGB").save(buf, "JPEG", quality=72)
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=432)
    page.insert_image(page.rect, stream=buf.getvalue())
    return doc


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    fpdf_docs = {
        "employee_handbook.pdf": employee_handbook(),
        "price_list_2025.pdf": price_list(),
        "solar_farm_report_2024.pdf": solar_report(),
        "coastal_ecology_journal.pdf": coastal_journal(),
        "water_resources_report_ar.pdf": water_report_ar(),
    }
    for name, d in fpdf_docs.items():
        d.output(str(OUT / name))
    scanned_invoice().save(str(OUT / "scanned_invoice_4471.pdf"))
    warranty_scan_ar().save(str(OUT / "warranty_certificate_scan_ar.pdf"))
    print("wrote", sorted(p.name for p in OUT.glob("*.pdf")))


if __name__ == "__main__":
    main()
