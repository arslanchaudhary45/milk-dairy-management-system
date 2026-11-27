#!/usr/bin/env python3
"""Milk Dairy Management System — Track customer milk deliveries, morning/evening quantities, payments, and monthly bills.

Architecture
------------
This module is the **service layer**: pure functions that own the data
and the rules. They raise :class:`DairyError` on bad input or a missing
record instead of printing or exiting, so the command-line app and
the Flask web app (``app.py``) can both use them. Data is stored as
JSON in ``dairy.json`` next to this file. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date, datetime

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dairy.json")

DATA_KEYS = ['customers', 'deliveries', 'payments']

class DairyError(ValueError):
    """Raised when an operation is invalid (bad input, missing record)."""


# ---------------------------------------------------------------------------
# Persistence
# ---------------------------------------------------------------------------

def load_data() -> dict:
    """Load the whole store; missing/corrupt file -> empty store."""
    if not os.path.exists(DATA_FILE):
        return {k: [] for k in DATA_KEYS}
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError:
            print(f"Warning: {DATA_FILE} is corrupted; starting empty.",
                  file=sys.stderr)
            return {k: [] for k in DATA_KEYS}
    if not isinstance(data, dict):
        return {k: [] for k in DATA_KEYS}
    for k in DATA_KEYS:
        data.setdefault(k, [])
    return data


def save_data(data: dict) -> None:
    """Persist the whole store as indented JSON."""
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def next_id(items: list[dict]) -> int:
    """Return the next free id for a list of records."""
    return max((r["id"] for r in items), default=0) + 1


def find(items: list[dict], record_id: int) -> dict | None:
    """Return the record with ``record_id``, or ``None``."""
    for r in items:
        if r["id"] == record_id:
            return r
    return None


def parse_date(value: str, name: str = "date") -> date:
    """Parse a ``YYYY-MM-DD`` string; raise DairyError on bad input."""
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        raise DairyError(f"invalid {name} {value!r}: expected YYYY-MM-DD")


def parse_float(value, name: str = "value") -> float:
    """Parse a number; raise DairyError on bad input."""
    try:
        return float(value)
    except (TypeError, ValueError):
        raise DairyError(f"invalid {name} {value!r}: expected a number")


def parse_int(value, name: str = "value") -> int:
    """Parse an integer; raise DairyError on bad input."""
    try:
        return int(value)
    except (TypeError, ValueError):
        raise DairyError(f"invalid {name} {value!r}: expected a whole number")


def _require_str(value, name: str) -> str:
    value = (value or "").strip() if isinstance(value, str) else value
    if not value or not isinstance(value, str):
        raise DairyError(f"{name} is required.")
    return value


def _validate(field: dict, value):
    """Validate/coerce one field value; returns the stored value."""
    name, typ = field["name"], field["type"]
    if value is None or value == "":
        if field.get("required"):
            raise DairyError(f"{field['label']} is required.")
        return field.get("default")
    if typ == "str":
        value = str(value).strip()
        if field.get("required") and not value:
            raise DairyError(f"{field['label']} is required.")
        return value
    if typ == "float":
        value = parse_float(value, field["label"])
        if value < 0:
            raise DairyError(f"{field['label']} cannot be negative.")
        return value
    if typ == "int":
        value = parse_int(value, field["label"])
        if value < 0:
            raise DairyError(f"{field['label']} cannot be negative.")
        return value
    if typ == "date":
        if isinstance(value, date):
            return value.isoformat()
        return parse_date(str(value), field["label"]).isoformat()
    if typ == "select":
        value = str(value).strip()
        if value not in (field.get("choices") or []):
            raise DairyError(f"invalid {field['label']} {value!r}: expected one of "
                        f"{chr(44).join(field['choices'])}.")
        return value
    return value


# ---------------------------------------------------------------------------
# Customers
# ---------------------------------------------------------------------------

FIELDS_CUSTOMER = [{'name': 'name', 'type': 'str', 'label': 'Name', 'required': True, 'default': None, 'choices': None, 'step': None}, {'name': 'phone', 'type': 'str', 'label': 'Phone', 'required': False, 'default': None, 'choices': None, 'step': None}, {'name': 'rate', 'type': 'float', 'label': 'Rate per litre (Rs)', 'required': True, 'default': None, 'choices': None, 'step': None}]


def add_customer(name=None, phone=None, rate=None) -> dict:
    """Create a customer, persist it and return it."""
    data = load_data()
    record = {"id": next_id(data["customers"])}
    for field in FIELDS_CUSTOMER:
        record[field["name"]] = _validate(field, locals()[field["name"]])
    data["customers"].append(record)
    save_data(data)
    return record


def list_customers() -> list[dict]:
    """Return all customers."""
    return load_data()["customers"]


def get_customer(record_id: int) -> dict:
    """Return one customer or raise DairyError."""
    record = find(load_data()["customers"], record_id)
    if record is None:
        raise DairyError(f"No customer with id {record_id}.")
    return record


def update_customer(record_id: int, name=None, phone=None, rate=None) -> tuple[dict, list[str]]:
    """Update a customer; returns ``(record, changed_fields)``."""
    data = load_data()
    record = find(data["customers"], record_id)
    if record is None:
        raise DairyError(f"No customer with id {record_id}.")
    changed: list[str] = []
    for field in FIELDS_CUSTOMER:
        value = locals()[field["name"]]
        if value is not None and value != "":
            record[field["name"]] = _validate(field, value)
            changed.append(field["label"])
    if not changed:
        raise DairyError("Nothing to change.")
    save_data(data)
    return record, changed


def delete_customer(record_id: int) -> dict:
    """Delete a customer and return it."""
    data = load_data()
    record = find(data["customers"], record_id)
    if record is None:
        raise DairyError(f"No customer with id {record_id}.")
    data["customers"].remove(record)
    save_data(data)
    return record


def format_customer(record: dict) -> str:
    """Render one customer as a line for the command line."""
    bits = [f"{f['name']}={record.get(f['name'], '-')}" for f in FIELDS_CUSTOMER]
    return f"[{record['id']}] " + " | ".join(bits)

# ---------------------------------------------------------------------------
# Deliveries
# ---------------------------------------------------------------------------

FIELDS_DELIVERY = [{'name': 'customer_id', 'type': 'int', 'label': 'Customer ID', 'required': True, 'default': None, 'choices': None, 'step': None}, {'name': 'date', 'type': 'date', 'label': 'Date', 'required': True, 'default': None, 'choices': None, 'step': None}, {'name': 'session', 'type': 'select', 'label': 'Session', 'required': True, 'default': None, 'choices': ['morning', 'evening'], 'step': None}, {'name': 'litres', 'type': 'float', 'label': 'Litres', 'required': True, 'default': None, 'choices': None, 'step': None}]


def add_delivery(customer_id=None, date=None, session=None, litres=None) -> dict:
    """Create a delivery, persist it and return it."""
    data = load_data()
    record = {"id": next_id(data["deliveries"])}
    for field in FIELDS_DELIVERY:
        record[field["name"]] = _validate(field, locals()[field["name"]])
    if find(data["customers"], record["customer_id"]) is None:
        raise DairyError(f"No customer with id {record['customer_id']}.")
    data["deliveries"].append(record)
    save_data(data)
    return record


def list_deliveries() -> list[dict]:
    """Return all deliveries."""
    return load_data()["deliveries"]


def get_delivery(record_id: int) -> dict:
    """Return one delivery or raise DairyError."""
    record = find(load_data()["deliveries"], record_id)
    if record is None:
        raise DairyError(f"No delivery with id {record_id}.")
    return record


def update_delivery(record_id: int, customer_id=None, date=None, session=None, litres=None) -> tuple[dict, list[str]]:
    """Update a delivery; returns ``(record, changed_fields)``."""
    data = load_data()
    record = find(data["deliveries"], record_id)
    if record is None:
        raise DairyError(f"No delivery with id {record_id}.")
    changed: list[str] = []
    for field in FIELDS_DELIVERY:
        value = locals()[field["name"]]
        if value is not None and value != "":
            record[field["name"]] = _validate(field, value)
            changed.append(field["label"])
    if not changed:
        raise DairyError("Nothing to change.")
    save_data(data)
    return record, changed


def delete_delivery(record_id: int) -> dict:
    """Delete a delivery and return it."""
    data = load_data()
    record = find(data["deliveries"], record_id)
    if record is None:
        raise DairyError(f"No delivery with id {record_id}.")
    data["deliveries"].remove(record)
    save_data(data)
    return record


def format_delivery(record: dict) -> str:
    """Render one delivery as a line for the command line."""
    bits = [f"{f['name']}={record.get(f['name'], '-')}" for f in FIELDS_DELIVERY]
    return f"[{record['id']}] " + " | ".join(bits)

# ---------------------------------------------------------------------------
# Payments
# ---------------------------------------------------------------------------

FIELDS_PAYMENT = [{'name': 'customer_id', 'type': 'int', 'label': 'Customer ID', 'required': True, 'default': None, 'choices': None, 'step': None}, {'name': 'amount', 'type': 'float', 'label': 'Amount (Rs)', 'required': True, 'default': None, 'choices': None, 'step': None}, {'name': 'date', 'type': 'date', 'label': 'Date', 'required': True, 'default': None, 'choices': None, 'step': None}, {'name': 'note', 'type': 'str', 'label': 'Note', 'required': False, 'default': None, 'choices': None, 'step': None}]


def add_payment(customer_id=None, amount=None, date=None, note=None) -> dict:
    """Create a payment, persist it and return it."""
    data = load_data()
    record = {"id": next_id(data["payments"])}
    for field in FIELDS_PAYMENT:
        record[field["name"]] = _validate(field, locals()[field["name"]])
    if find(data["customers"], record["customer_id"]) is None:
        raise DairyError(f"No customer with id {record['customer_id']}.")
    data["payments"].append(record)
    save_data(data)
    return record


def list_payments() -> list[dict]:
    """Return all payments."""
    return load_data()["payments"]


def get_payment(record_id: int) -> dict:
    """Return one payment or raise DairyError."""
    record = find(load_data()["payments"], record_id)
    if record is None:
        raise DairyError(f"No payment with id {record_id}.")
    return record


def update_payment(record_id: int, customer_id=None, amount=None, date=None, note=None) -> tuple[dict, list[str]]:
    """Update a payment; returns ``(record, changed_fields)``."""
    data = load_data()
    record = find(data["payments"], record_id)
    if record is None:
        raise DairyError(f"No payment with id {record_id}.")
    changed: list[str] = []
    for field in FIELDS_PAYMENT:
        value = locals()[field["name"]]
        if value is not None and value != "":
            record[field["name"]] = _validate(field, value)
            changed.append(field["label"])
    if not changed:
        raise DairyError("Nothing to change.")
    save_data(data)
    return record, changed


def delete_payment(record_id: int) -> dict:
    """Delete a payment and return it."""
    data = load_data()
    record = find(data["payments"], record_id)
    if record is None:
        raise DairyError(f"No payment with id {record_id}.")
    data["payments"].remove(record)
    save_data(data)
    return record


def format_payment(record: dict) -> str:
    """Render one payment as a line for the command line."""
    bits = [f"{f['name']}={record.get(f['name'], '-')}" for f in FIELDS_PAYMENT]
    return f"[{record['id']}] " + " | ".join(bits)


def _month_key(d: str, year: int, month: int) -> bool:
    return d.startswith(f"{year:04d}-{month:02d}")


def customer_litres(customer_id: int, year: int, month: int) -> dict:
    """Litres delivered by one customer in a month, split by session."""
    rows = [d for d in load_data()["deliveries"]
            if d["customer_id"] == customer_id and _month_key(d["date"], year, month)]
    return {
        "morning": sum(d["litres"] for d in rows if d["session"] == "morning"),
        "evening": sum(d["litres"] for d in rows if d["session"] == "evening"),
        "total": sum(d["litres"] for d in rows),
    }


def customer_payments(customer_id: int, year: int, month: int) -> float:
    """Payments made by one customer in a month."""
    return sum(p["amount"] for p in load_data()["payments"]
               if p["customer_id"] == customer_id and _month_key(p["date"], year, month))


def monthly_bill(customer_id: int, year: int, month: int) -> dict:
    """Monthly bill: litres x rate, minus payments in that month.

    Returns litres, rate, gross, paid and the amount still due.
    """
    customer = get_customer(customer_id)
    litres = customer_litres(customer_id, year, month)
    gross = round(litres["total"] * customer["rate"], 2)
    paid = customer_payments(customer_id, year, month)
    return {"customer": customer, "year": year, "month": month,
            "litres": litres, "rate": customer["rate"],
            "gross": gross, "paid": paid, "due": round(gross - paid, 2)}


def stats() -> list[dict]:
    """Dashboard stat cards."""
    data = load_data()
    today = date.today().isoformat()
    today_litres = sum(d["litres"] for d in data["deliveries"] if d["date"] == today)
    month = today[:7]
    month_litres = sum(d["litres"] for d in data["deliveries"] if d["date"].startswith(month))
    return [
        {"label": "Customers", "value": len(data["customers"]), "class": ""},
        {"label": "Litres today", "value": f"{today_litres:g}", "class": ""},
        {"label": "Litres this month", "value": f"{month_litres:g}", "class": ""},
        {"label": "Deliveries", "value": len(data["deliveries"]), "class": ""},
    ]


# ---------------------------------------------------------------------------
# Command-line interface
# ---------------------------------------------------------------------------

def _cmd(fn, *args, **kwargs) -> int:
    """Run a service call, printing errors instead of crashing."""
    try:
        result = fn(*args, **kwargs)
    except DairyError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    if isinstance(result, tuple):
        result = result[0]
    if isinstance(result, dict):
        print(f"OK: {result}")
    elif isinstance(result, list):
        if not result:
            print("No records found.")
        for r in result:
            print(r if isinstance(r, str) else r)
    elif result is not None:
        print(result)
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line argument parser."""
    parser = argparse.ArgumentParser(prog="dairy.py",
        description="Milk Dairy Management System — Track customer milk deliveries, morning/evening quantities, payments, and monthly bills.")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("add-customer", help="Add a customer.")
    p.add_argument("--name", default=None, help="Name.")
    p.add_argument("--phone", default=None, help="Phone.")
    p.add_argument("--rate", type=parse_float, default=None, help="Rate per litre (Rs).")
    p.set_defaults(func=lambda a: _cmd(add_customer, **{f["name"]: getattr(a, f["name"]) for f in FIELDS_CUSTOMER}))

    p = sub.add_parser("list-customers", help="List customers.")
    p.set_defaults(func=lambda a: _cmd(list_customers))

    p = sub.add_parser("delete-customer", help="Delete a customer.")
    p.add_argument("id", type=int, help="Customer id.")
    p.set_defaults(func=lambda a: _cmd(delete_customer, a.id))

    p = sub.add_parser("edit-customer", help="Edit a customer.")
    p.add_argument("id", type=int, help="Customers id.")
    p.add_argument("--name", default=None, help="New name.")
    p.add_argument("--phone", default=None, help="New phone.")
    p.add_argument("--rate", type=parse_float, default=None, help="New rate per litre (rs).")
    p.set_defaults(func=lambda a: _cmd(update_customer, a.id, **{f["name"]: getattr(a, f["name"]) for f in FIELDS_CUSTOMER}))

    p = sub.add_parser("add-delivery", help="Add a delivery.")
    p.add_argument("--customer-id", type=parse_int, default=None, help="Customer ID.")
    p.add_argument("--date", type=parse_date, default=None, help="Date.")
    p.add_argument("--session", choices=['morning', 'evening'], default=None, help="Session.")
    p.add_argument("--litres", type=parse_float, default=None, help="Litres.")
    p.set_defaults(func=lambda a: _cmd(add_delivery, **{f["name"]: getattr(a, f["name"]) for f in FIELDS_DELIVERY}))

    p = sub.add_parser("list-deliveries", help="List deliveries.")
    p.set_defaults(func=lambda a: _cmd(list_deliveries))

    p = sub.add_parser("delete-delivery", help="Delete a delivery.")
    p.add_argument("id", type=int, help="Deliverie id.")
    p.set_defaults(func=lambda a: _cmd(delete_delivery, a.id))

    p = sub.add_parser("edit-delivery", help="Edit a delivery.")
    p.add_argument("id", type=int, help="Deliveries id.")
    p.add_argument("--customer-id", type=parse_int, default=None, help="New customer id.")
    p.add_argument("--date", type=parse_date, default=None, help="New date.")
    p.add_argument("--session", choices=['morning', 'evening'], default=None, help="New session.")
    p.add_argument("--litres", type=parse_float, default=None, help="New litres.")
    p.set_defaults(func=lambda a: _cmd(update_delivery, a.id, **{f["name"]: getattr(a, f["name"]) for f in FIELDS_DELIVERY}))

    p = sub.add_parser("add-payment", help="Add a payment.")
    p.add_argument("--customer-id", type=parse_int, default=None, help="Customer ID.")
    p.add_argument("--amount", type=parse_float, default=None, help="Amount (Rs).")
    p.add_argument("--date", type=parse_date, default=None, help="Date.")
    p.add_argument("--note", default=None, help="Note.")
    p.set_defaults(func=lambda a: _cmd(add_payment, **{f["name"]: getattr(a, f["name"]) for f in FIELDS_PAYMENT}))

    p = sub.add_parser("list-payments", help="List payments.")
    p.set_defaults(func=lambda a: _cmd(list_payments))

    p = sub.add_parser("delete-payment", help="Delete a payment.")
    p.add_argument("id", type=int, help="Payment id.")
    p.set_defaults(func=lambda a: _cmd(delete_payment, a.id))

    p = sub.add_parser("edit-payment", help="Edit a payment.")
    p.add_argument("id", type=int, help="Payments id.")
    p.add_argument("--customer-id", type=parse_int, default=None, help="New customer id.")
    p.add_argument("--amount", type=parse_float, default=None, help="New amount (rs).")
    p.add_argument("--date", type=parse_date, default=None, help="New date.")
    p.add_argument("--note", default=None, help="New note.")
    p.set_defaults(func=lambda a: _cmd(update_payment, a.id, **{f["name"]: getattr(a, f["name"]) for f in FIELDS_PAYMENT}))


    p = sub.add_parser("bill", help="Monthly bill for a customer.")
    p.add_argument("customer_id", type=int, help="Customer id.")
    p.add_argument("--month", default=None, help="Month as YYYY-MM (default: current month).")
    def _bill(a):
        ym = a.month or date.today().strftime("%Y-%m")
        try:
            y, m = int(ym[:4]), int(ym[5:7])
        except ValueError:
            raise DairyError(f"invalid month {ym!r}: expected YYYY-MM")
        b = monthly_bill(a.customer_id, y, m)
        return (f"Bill for {b['customer']['name']} ({y}-{m:02d}): "
                f"{b['litres']['total']:g} litres (morning {b['litres']['morning']:g}, "
                f"evening {b['litres']['evening']:g}) x Rs {b['rate']:g} = Rs {b['gross']:,.2f}, "
                f"paid Rs {b['paid']:,.2f}, due Rs {b['due']:,.2f}")
    p.set_defaults(func=lambda a: _cmd(_bill, a))

    return parser


def main(argv: list[str] | None = None) -> int:
    """Entry point for the command-line app."""
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
