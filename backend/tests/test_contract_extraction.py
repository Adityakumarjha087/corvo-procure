"""Contract text extraction tests that run without the task kit."""
from datetime import date

from app.ingest.contract_pdf import extract_contract

SAMPLE = """
Rate Contract
Contract No: RC-2026-031
This agreement is made between Corvo Industries and Acme Fasteners Pvt Ltd, Pune (Supplier ID S012).
The contract is valid from 2026-01-01 to 2026-12-31.
Total purchases shall not exceed INR 12,50,000.50 during the term.
Schedule A
1 ITM-1001 Hex bolt M8 EA 9.50
2 ITM-1002 Washer 8mm EA 1,200
For the supplier
"""


def test_extracts_header_fields_and_lines():
    c = extract_contract(SAMPLE)
    assert c["contract_id"] == "RC-2026-031"
    assert c["supplier_id"] == "S012"
    assert c["supplier_name"] == "Acme Fasteners Pvt Ltd"
    assert c["start_date"] == date(2026, 1, 1)
    assert c["end_date"] == date(2026, 12, 31)
    assert c["value_cap"] == 1250000.5
    assert [(l["item_code"], l["uom"], l["rate"]) for l in c["lines"]] == [("ITM-1001", "EA", 9.5), ("ITM-1002", "EA", 1200.0)]
    assert c["warnings"] == []
    assert c["source"] == "pdf"


def test_missing_fields_are_reported_as_warnings():
    c = extract_contract("Nothing useful here")
    assert c["contract_id"] is None and c["value_cap"] is None and c["lines"] == []
    joined = " ".join(c["warnings"])
    for field in ("contract id", "supplier id", "start date", "end date", "value cap"):
        assert field in joined
    assert "No item lines" in joined


def test_end_before_start_is_flagged():
    text = SAMPLE.replace("2026-01-01 to 2026-12-31", "2026-12-31 to 2026-01-01")
    assert "End date is before start date." in extract_contract(text)["warnings"]


def test_supplier_id_without_a_name_still_reads():
    c = extract_contract("Contract No: RC-2026-010 with Supplier ID S7")
    assert c["supplier_id"] == "S7"
    assert c["supplier_name"] is None
