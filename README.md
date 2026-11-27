# Milk Dairy Management System

Track customer milk deliveries, morning/evening quantities, payments, and monthly bills. Data is stored in `dairy.json` next to the code. Use it from the command line or from the web app below.

## Web app

```bash
cd milk-dairy-management-system
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5000 in your browser. The web app covers customers, daily morning/evening deliveries and payments, and monthly bills per customer.
 Set the `PORT` environment variable to run on a different port.

## Requirements

- Python 3.12+
- Flask (for the web app only; see `requirements.txt`)

## Command line

```bash
cd milk-dairy-management-system
python3 dairy.py --help
```

### Customers

```bash
python3 dairy.py add-customer --name <name> --rate <rate>
python3 dairy.py list-customers
python3 dairy.py edit-customer 1 --name <new-value>
python3 dairy.py delete-customer 1
```

### Deliveries

```bash
python3 dairy.py add-delivery --customer-id <customer_id> --date <date> --session <session> --litres <litres>
python3 dairy.py list-deliveries
python3 dairy.py edit-delivery 1 --customer-id <new-value>
python3 dairy.py delete-delivery 1
```

### Payments

```bash
python3 dairy.py add-payment --customer-id <customer_id> --amount <amount> --date <date>
python3 dairy.py list-payments
python3 dairy.py edit-payment 1 --customer-id <new-value>
python3 dairy.py delete-payment 1
```

## Tests

```bash
python -m pytest tests/ -q
```

## Data

Records are saved in `dairy.json` in this folder.
