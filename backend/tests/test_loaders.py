"""CSV loader tests that run without the task kit."""
from datetime import date, datetime

from app.engine import loaders


def test_parse_date_accepts_the_supported_formats():
    expected = date(2026, 3, 7)
    for text in ("2026-03-07", "07-03-2026", "07/03/2026", "2026/03/07", "07-Mar-2026", "07 Mar 2026", " 2026-03-07 "):
        assert loaders.parse_date(text) == expected
    assert loaders.parse_date("") is None
    assert loaders.parse_date(None) is None
    assert loaders.parse_date("not a date") is None


def test_parse_datetime_falls_back_to_a_plain_date():
    assert loaders.parse_datetime("2026-03-07 09:30") == datetime(2026, 3, 7, 9, 30)
    assert loaders.parse_datetime("2026-03-07T09:30:15") == datetime(2026, 3, 7, 9, 30, 15)
    assert loaders.parse_datetime("07/03/2026") == datetime(2026, 3, 7)
    assert loaders.parse_datetime("garbage") is None


def test_rows_strip_bom_and_whitespace():
    rows = loaders._rows("﻿a, b \n 1 , two \n")
    assert rows == [{"a": "1", "b": "two"}]


def test_numbers_tolerate_thousand_separators_and_blanks():
    assert loaders._f("1,250.50") == 1250.5
    assert loaders._f("") is None
    assert loaders._f(None) is None
    assert loaders._f("n/a") is None


def test_suppliers_split_categories_and_default_status():
    text = "supplier_id,name,city,categories,on_time_pct,quality_rating\nS1,Acme,Pune,Fasteners; Tools ,92.5,4.5\n"
    s = loaders.suppliers_from_csv(text)["S1"]
    assert s.status == "Active"
    assert s.categories == ("Fasteners", "Tools")
    assert s.on_time_pct == 92.5


def test_pos_parse_the_on_time_flag():
    text = (
        "po_number,po_date,supplier_id,item_code,quantity,uom,unit_price,plant,delivered_on_time\n"
        "P1,2026-01-02,S1,I1,\"1,000\",EA,2.5,PL1,Yes\n"
        "P2,2026-01-03,S1,I1,5,EA,2.5,PL1,false\n"
    )
    pos = loaders.pos_from_csv(text)
    assert [p.delivered_on_time for p in pos] == [True, False]
    assert pos[0].quantity == 1000.0
    assert pos[0].po_date == date(2026, 1, 2)


def test_contract_lines_attach_to_their_contract_and_orphans_are_ignored():
    register = (
        "contract_id,supplier_id,supplier_name,start_date,end_date,value_cap,consumed_value\n"
        "C1,S1,Acme,2026-01-01,2026-12-31,\"100,000\",\n"
    )
    lines = "contract_id,item_code,rate,description,uom\nC1,I1,9.5,Bolt,EA\nC9,I2,1,Nut,EA\n"
    contracts = loaders.contracts_from_csv(register, lines)
    assert set(contracts) == {"C1"}
    assert contracts["C1"].value_cap == 100000.0
    assert contracts["C1"].consumed_value == 0.0
    assert contracts["C1"].lines["I1"].rate == 9.5


def test_pr_lines_normalise_fields_and_fill_missing_ones():
    text = (
        "pr_no,pr_line,created_at,plant,item_code,quantity,uom,need_by_date,urgency\n"
        "PR1,2,2026-03-07 09:30,pl1,ab-1,10,ea,2026-03-20,URGENT\n"
        ",x,,,,,,,\n"
    )
    first, second = loaders.pr_lines_from_csv(text)
    assert (first.pr_no, first.pr_line) == ("PR1", 2)
    assert (first.plant, first.item_code, first.uom) == ("PL1", "AB-1", "EA")
    assert first.urgency == "Urgent"
    assert first.need_by_date == date(2026, 3, 20)
    assert second.pr_no == "ROW-2"
    assert second.pr_line == 2
    assert second.quantity is None
    assert second.urgency == "Normal"
