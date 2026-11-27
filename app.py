#!/usr/bin/env python3
"""Milk Dairy Management System — web UI (Flask).

Reuses the logic in dairy.py; this file only adds HTTP routes and pages.
Run it with:

    pip install -r requirements.txt
    python app.py

Then open http://127.0.0.1:5000 in your browser.
Set the PORT environment variable to use a different port.
The command-line app still works exactly as before: python3 dairy.py --help
"""

import os
import sys
from datetime import date, datetime

from flask import Flask, flash, redirect, render_template, request, url_for

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import dairy

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-key")

APP_NAME = "Milk Dairy Management System"
APP_TAGLINE = "Track customer milk deliveries, morning/evening quantities, payments, and monthly bills."

ENTITIES = [{'key': 'customers', 'singular': 'customer', 'label': 'Customers', 'fields': [{'name': 'name', 'type': 'str', 'label': 'Name', 'required': True, 'default': None, 'choices': None, 'step': None}, {'name': 'phone', 'type': 'str', 'label': 'Phone', 'required': False, 'default': None, 'choices': None, 'step': None}, {'name': 'rate', 'type': 'float', 'label': 'Rate per litre (Rs)', 'required': True, 'default': None, 'choices': None, 'step': None}]}, {'key': 'deliveries', 'singular': 'delivery', 'label': 'Deliveries', 'fields': [{'name': 'customer_id', 'type': 'int', 'label': 'Customer ID', 'required': True, 'default': None, 'choices': None, 'step': None}, {'name': 'date', 'type': 'date', 'label': 'Date', 'required': True, 'default': None, 'choices': None, 'step': None}, {'name': 'session', 'type': 'select', 'label': 'Session', 'required': True, 'default': None, 'choices': ['morning', 'evening'], 'step': None}, {'name': 'litres', 'type': 'float', 'label': 'Litres', 'required': True, 'default': None, 'choices': None, 'step': None}], 'extra_add': '    if find(data["customers"], record["customer_id"]) is None:\n        raise DairyError(f"No customer with id {record[\'customer_id\']}.")'}, {'key': 'payments', 'singular': 'payment', 'label': 'Payments', 'fields': [{'name': 'customer_id', 'type': 'int', 'label': 'Customer ID', 'required': True, 'default': None, 'choices': None, 'step': None}, {'name': 'amount', 'type': 'float', 'label': 'Amount (Rs)', 'required': True, 'default': None, 'choices': None, 'step': None}, {'name': 'date', 'type': 'date', 'label': 'Date', 'required': True, 'default': None, 'choices': None, 'step': None}, {'name': 'note', 'type': 'str', 'label': 'Note', 'required': False, 'default': None, 'choices': None, 'step': None}], 'extra_add': '    if find(data["customers"], record["customer_id"]) is None:\n        raise DairyError(f"No customer with id {record[\'customer_id\']}.")'}]


def _entity(key):
    for e in ENTITIES:
        if e["key"] == key:
            return e
    return None


def _parse_field(field, raw):
    """Coerce one form value; returns None for blank, raises ValueError."""
    raw = (raw or "").strip()
    if not raw:
        return None
    typ = field["type"]
    if typ == "float":
        return float(raw)
    if typ == "int":
        return int(raw)
    if typ == "date":
        return datetime.strptime(raw, "%Y-%m-%d").date()
    return raw


def _display(record, field, data):
    """Human-readable cell value; resolves *_id fields to names."""
    value = record.get(field["name"])
    if value is None or value == "":
        return "–"
    name = field["name"]
    if name.endswith("_id"):
        plural = name[:-3] + "s"
        if plural.endswith("ys"):
            plural = plural[:-3] + "ies"
        for other in data.get(plural, []):
            if other["id"] == value:
                return other.get("name") or other.get("title") or str(value)
        return str(value)
    if isinstance(value, float):
        return f"{value:,.2f}"
    return str(value)


@app.context_processor
def inject_globals():
    return {"app_name": APP_NAME, "app_tagline": APP_TAGLINE}


@app.route("/")
def index():
    data = dairy.load_data()
    stats = dairy.stats() if hasattr(dairy, "stats") else []
    sections = []
    for e in ENTITIES:
        rows = []
        for r in data.get(e["key"], []):
            cells = [_display(r, f, data) for f in e["fields"]]
            rows.append({"id": r["id"], "cells": cells, "raw": r})
        sections.append({**e, "rows": rows})
    extra = {}
    if hasattr(dairy, "index_extra"):
        extra = dairy.index_extra(data) or {}
    return render_template("index.html", stats=stats, sections=sections, extra=extra)


@app.route("/add/<key>", methods=["POST"])
def add(key):
    e = _entity(key)
    if e is None:
        flash(f"Unknown section {key}.", "error")
        return redirect(url_for("index"))
    kwargs = {}
    try:
        for f in e["fields"]:
            kwargs[f["name"]] = _parse_field(f, request.form.get(f["name"]))
    except ValueError:
        flash("Check the numbers and dates — one value was invalid.", "error")
        return redirect(url_for("index"))
    try:
        record = getattr(dairy, "add_" + e["singular"])(**kwargs)
    except Exception as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    flash(f"Added {e['singular']} #{record['id']}.", "success")
    return redirect(url_for("index"))


@app.route("/delete/<key>/<int:record_id>", methods=["POST"])
def delete(key, record_id):
    e = _entity(key)
    if e is None:
        flash(f"Unknown section {key}.", "error")
        return redirect(url_for("index"))
    try:
        getattr(dairy, "delete_" + e["singular"])(record_id)
    except Exception as exc:
        flash(str(exc), "error")
    else:
        flash(f"Deleted {e['singular']} #{record_id}.", "success")
    return redirect(url_for("index"))


@app.route("/edit/<key>/<int:record_id>")
def edit_form(key, record_id):
    e = _entity(key)
    if e is None:
        flash(f"Unknown section {key}.", "error")
        return redirect(url_for("index"))
    try:
        record = getattr(dairy, "get_" + e["singular"])(record_id)
    except Exception as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    return render_template("edit.html", entity=e, record=record)


@app.route("/edit/<key>/<int:record_id>", methods=["POST"])
def edit(key, record_id):
    e = _entity(key)
    if e is None:
        flash(f"Unknown section {key}.", "error")
        return redirect(url_for("index"))
    kwargs = {}
    try:
        for f in e["fields"]:
            kwargs[f["name"]] = _parse_field(f, request.form.get(f["name"]))
    except ValueError:
        flash("Check the numbers and dates — one value was invalid.", "error")
        return redirect(url_for("edit_form", key=key, record_id=record_id))
    try:
        getattr(dairy, "update_" + e["singular"])(record_id, **kwargs)
    except Exception as exc:
        flash(str(exc), "error")
        return redirect(url_for("edit_form", key=key, record_id=record_id))
    flash(f"Updated {e['singular']} #{record_id}.", "success")
    return redirect(url_for("index"))



@app.route("/bill/<int:customer_id>")
def bill(customer_id):
    month = request.args.get("month") or date.today().strftime("%Y-%m")
    try:
        year, mon = int(month[:4]), int(month[5:7])
        b = dairy.monthly_bill(customer_id, year, mon)
    except Exception as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    return render_template("bill.html", bill=b, month=f"{year:04d}-{mon:02d}")


@app.route("/bill-lookup", methods=["POST"])
def bill_lookup():
    try:
        customer_id = int(request.form.get("customer_id", ""))
    except ValueError:
        flash("Enter a valid customer id.", "error")
        return redirect(url_for("index"))
    month = (request.form.get("month") or "").strip()
    return redirect(url_for("bill", customer_id=customer_id, month=month or None))



if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="127.0.0.1", port=port)
