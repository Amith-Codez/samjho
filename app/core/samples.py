"""Sample reports so anyone can try Samjho without uploading anything personal."""

from __future__ import annotations

from datetime import date

from app.models import DatedReport, ReportRow


def _rows(*items: tuple[str, str, str, str, str]) -> list[ReportRow]:
    return [ReportRow(name=n, value=v, unit=u, range_text=r, flag=f) for n, v, u, r, f in items]


LATEST = DatedReport(
    taken_on=date(2026, 12, 2),
    rows=_rows(
        ("Haemoglobin", "11.2", "g/dL", "12.0 - 15.5", "L"),
        ("Total WBC Count", "7,400", "/cumm", "4,000 - 11,000", ""),
        ("Platelet Count", "2.6", "lakhs/cumm", "1.5 - 4.5", ""),
        ("MCV", "76", "fL", "80 - 100", "L"),
        ("Mean Platelet Volume (MPV)", "9.8", "fL", "7.5 - 11.5", ""),
        ("Fasting Blood Sugar", "104", "mg/dL", "70 - 100", "H"),
        ("HbA1c", "5.8", "%", "4.0 - 5.6", "H"),
        ("Total Cholesterol", "186", "mg/dL", "< 200", ""),
        ("LDL Cholesterol", "112", "mg/dL", "< 100", "H"),
        ("HDL Cholesterol", "52", "mg/dL", "> 40", ""),
        ("Triglycerides", "140", "mg/dL", "< 150", ""),
        ("TSH", "3.1", "µIU/mL", "0.4 - 4.0", ""),
        ("S. Creatinine", "0.8", "mg/dL", "0.6 - 1.1", ""),
        ("Vitamin D", "18", "ng/mL", "30 - 100", "L"),
    ),
)
EARLIER = DatedReport(
    taken_on=date(2026, 6, 10),
    rows=_rows(
        ("Haemoglobin", "10.6", "g/dL", "12.0 - 15.5", "L"),
        ("MCV", "74", "fL", "80 - 100", "L"),
        ("Fasting Blood Sugar", "98", "mg/dL", "70 - 100", ""),
        ("HbA1c", "5.6", "%", "4.0 - 5.6", ""),
        ("LDL Cholesterol", "124", "mg/dL", "< 100", "H"),
        ("TSH", "3.4", "µIU/mL", "0.4 - 4.0", ""),
        ("Vitamin D", "14", "ng/mL", "30 - 100", "L"),
    ),
)
PASTE = """CITY DIAGNOSTICS - COMPLETE BLOOD COUNT
Haemoglobin 11.2 L g/dL 12.0 - 15.5
Total WBC Count 7,400 /cumm 4,000 - 11,000
Platelet Count 2.6 lakhs/cumm 1.5 - 4.5
Fasting Blood Sugar 104 H mg/dL 70 - 100
TSH 3.1 µIU/mL 0.4 - 4.0
Vitamin B12 180 L pg/mL 200 - 900"""
