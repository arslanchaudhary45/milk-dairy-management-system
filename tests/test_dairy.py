"""Tests for dairy core logic."""

import pytest

import dairy

@pytest.fixture(autouse=True)
def _isolated(tmp_path, monkeypatch):
    """Point the JSON store at a temp file so tests never touch real data."""
    monkeypatch.setattr(dairy, "DATA_FILE", str(tmp_path / "dairy.json"))
    return tmp_path

def test_add_list_delete_customer():
    r = dairy.add_customer(**{'name': 'Test Name', 'phone': 'Test Phone', 'rate': 10.5})
    assert r["id"] == 1
    assert len(dairy.list_customers()) == 1
    deleted = dairy.delete_customer(1)
    assert deleted["id"] == 1
    assert dairy.list_customers() == []

def test_delete_missing_customer_raises():
    with pytest.raises(dairy.DairyError):
        dairy.delete_customer(999)

def test_add_customer_blank_required_raises():
    with pytest.raises(dairy.DairyError):
        dairy.add_customer(**{'name': '   ', 'phone': 'Test Phone', 'rate': 10.5})

def test_add_customer_negative_raises():
    with pytest.raises(dairy.DairyError):
        dairy.add_customer(**{'name': 'Test Name', 'phone': 'Test Phone', 'rate': -1})

def test_add_list_delete_delivery():
    dairy.add_customer(**{'name': 'Test Name', 'phone': 'Test Phone', 'rate': 10.5})
    r = dairy.add_delivery(**{'customer_id': 1, 'date': '2026-11-27', 'session': 'morning', 'litres': 10.5})
    assert r["id"] == 1
    assert len(dairy.list_deliveries()) == 1
    deleted = dairy.delete_delivery(1)
    assert deleted["id"] == 1
    assert dairy.list_deliveries() == []

def test_delete_missing_delivery_raises():
    with pytest.raises(dairy.DairyError):
        dairy.delete_delivery(999)

def test_add_delivery_negative_raises():
    with pytest.raises(dairy.DairyError):
        dairy.add_delivery(**{'customer_id': -1, 'date': '2026-11-27', 'session': 'morning', 'litres': 10.5})

def test_add_list_delete_payment():
    dairy.add_customer(**{'name': 'Test Name', 'phone': 'Test Phone', 'rate': 10.5})
    r = dairy.add_payment(**{'customer_id': 1, 'amount': 10.5, 'date': '2026-11-27', 'note': 'Test Note'})
    assert r["id"] == 1
    assert len(dairy.list_payments()) == 1
    deleted = dairy.delete_payment(1)
    assert deleted["id"] == 1
    assert dairy.list_payments() == []

def test_delete_missing_payment_raises():
    with pytest.raises(dairy.DairyError):
        dairy.delete_payment(999)

def test_add_payment_negative_raises():
    with pytest.raises(dairy.DairyError):
        dairy.add_payment(**{'customer_id': -1, 'amount': 10.5, 'date': '2026-11-27', 'note': 'Test Note'})


def test_monthly_bill_math():
    dairy.add_customer(name="Test", phone="0300", rate=200.0)
    dairy.add_delivery(customer_id=1, date="2026-11-05", session="morning", litres=2.0)
    dairy.add_delivery(customer_id=1, date="2026-11-05", session="evening", litres=1.0)
    dairy.add_payment(customer_id=1, amount=100.0, date="2026-11-10", note="")
    b = dairy.monthly_bill(1, 2026, 11)
    assert b["litres"] == {"morning": 2.0, "evening": 1.0, "total": 3.0}
    assert b["gross"] == 600.0 and b["paid"] == 100.0 and b["due"] == 500.0


def test_delivery_unknown_customer_raises():
    with pytest.raises(dairy.DairyError):
        dairy.add_delivery(customer_id=99, date="2026-11-27", session="morning", litres=1.0)
