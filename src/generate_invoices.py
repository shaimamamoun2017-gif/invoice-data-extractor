import random
import json

rng = random.Random(42)

VENDORS = [
    "Al Noor Office Supplies", "Desert Line Logistics", "Blue Palm Catering",
    "Falcon Tech Solutions", "Oasis Cleaning Services", "Red Sea Printing House",
    "Najd Furniture Trading", "Gulf Stream IT Services", "Sahara Auto Parts",
    "Pearl Marketing Agency", "Mada Electrical Works", "Horizon Training Center",
]
CUSTOMERS = [
    "Riyadh Bright Co.", "Eastern Coast Trading", "Al Amal Clinic",
    "Nakheel Real Estate", "Tabuk Fresh Foods", "Jeddah Learning Hub",
    "Dammam Auto Group", "Qassim Retail Chain", "Abha Hospitality Ltd.",
    "Madina Pharma Supply",
]
ITEMS = [
    ("A4 paper (box)", 18.0, 40.0), ("Printer toner cartridge", 120.0, 400.0),
    ("Office chair", 250.0, 900.0), ("Consulting hour", 150.0, 500.0),
    ("Website maintenance (month)", 300.0, 1200.0), ("Courier delivery", 20.0, 90.0),
    ("Catering platter", 85.0, 250.0), ("Cleaning service (visit)", 100.0, 350.0),
    ("Laptop bag", 60.0, 180.0), ("USB flash drive 64GB", 25.0, 70.0),
    ("Training session (seat)", 200.0, 650.0), ("LED desk lamp", 45.0, 130.0),
    ("Wireless mouse", 30.0, 95.0), ("Banner printing (m2)", 35.0, 110.0),
]
CURRENCIES = {"SAR": 0.15, "AED": 0.05, "USD": 0.08, "EUR": 0.20}
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]

# fault plan: invoice index (0-based) -> fault type
FAULTS = {
    2: "missing_invoice_number", 5: "missing_total", 7: "wrong_total",
    9: "wrong_line_total", 12: "subtotal_mismatch", 14: "vat_mismatch",
    17: "due_before_invoice", 19: "impossible_date", 21: "unsupported_currency",
    23: "missing_customer",
}
FAULT_RULES = {
    "missing_invoice_number": ["R1"], "missing_total": ["R1"],
    "wrong_total": ["R7"], "wrong_line_total": ["R4"],
    "subtotal_mismatch": ["R5"], "vat_mismatch": ["R6"],
    "due_before_invoice": ["R3"], "impossible_date": ["R2"],
    "unsupported_currency": ["R8"], "missing_customer": ["R1"],
}
# layouts: 0 prints VAT rate with ISO dates, 1 hides the VAT rate with long dates,
# 2 prints VAT rate with DD/MM/YYYY dates
LAYOUT_PLAN = [0, 1, 2, 0, 1, 2, 0, 1, 2, 0, 1, 2, 0, 1, 2, 0, 1, 2, 0, 1, 2, 0, 1, 2, 0]
NO_RATE_LAYOUT = 1


def r2(x):
    return round(x + 1e-9, 2)


def fmt_date(iso, layout):
    y, m, d = iso.split("-")
    if layout == 0:
        return iso
    if layout == 1:
        return f"{int(d)} {MONTHS[int(m) - 1]} {y}"
    return f"{d}/{m}/{y}"


def money(x):
    return f"{x:,.2f}"


def build(i):
    fault = FAULTS.get(i)
    layout = LAYOUT_PLAN[i]
    if fault == "vat_mismatch" and layout == NO_RATE_LAYOUT:
        layout = 0
    currency = "SAR" if i % 5 != 4 else ["AED", "USD", "EUR"][(i // 5) % 3]
    rate = CURRENCIES[currency]
    vendor = VENDORS[i % len(VENDORS)]
    customer = CUSTOMERS[(i * 3 + 1) % len(CUSTOMERS)]
    month = rng.randint(1, 12)
    day = rng.randint(13, 27)
    inv_date = f"2026-{month:02d}-{day:02d}"
    due_month = month % 12 + 1
    due_year = 2026 if month < 12 else 2027
    due_date = f"{due_year}-{due_month:02d}-{day:02d}"
    number = f"INV-{2026}-{1000 + i * 7 + rng.randint(0, 5)}"

    items = []
    for desc, lo, hi in rng.sample(ITEMS, rng.randint(2, 4)):
        qty = rng.randint(1, 10)
        unit = r2(rng.uniform(lo, hi))
        items.append({"description": desc, "quantity": qty, "unit_price": unit,
                      "line_total": r2(qty * unit)})
    subtotal = r2(sum(it["line_total"] for it in items))
    vat = r2(subtotal * rate)
    total = r2(subtotal + vat)

    printed = {"invoice_number": number, "invoice_date": inv_date, "due_date": due_date,
               "vendor_name": vendor, "customer_name": customer, "currency": currency,
               "line_items": items, "subtotal": subtotal,
               "vat_rate": None if layout == NO_RATE_LAYOUT else rate,
               "vat_amount": vat, "total": total}

    if fault == "missing_invoice_number":
        printed["invoice_number"] = None
    elif fault == "missing_total":
        printed["total"] = None
    elif fault == "wrong_total":
        printed["total"] = r2(total + rng.choice([50.0, 75.5, 120.0]))
    elif fault == "wrong_line_total":
        printed["line_items"][0]["line_total"] = r2(items[0]["line_total"] + 40.0)
        printed["subtotal"] = r2(sum(it["line_total"] for it in printed["line_items"]))
        printed["vat_amount"] = r2(printed["subtotal"] * rate)
        printed["total"] = r2(printed["subtotal"] + printed["vat_amount"])
        # only R4 is broken: R5, R6 and R7 stay consistent with the printed line totals
    elif fault == "subtotal_mismatch":
        printed["subtotal"] = r2(subtotal + 60.0)
        printed["vat_amount"] = r2(printed["subtotal"] * rate)
        printed["total"] = r2(printed["subtotal"] + printed["vat_amount"])
    elif fault == "vat_mismatch":
        printed["vat_amount"] = r2(vat + 25.0)
        printed["total"] = r2(subtotal + printed["vat_amount"])
    elif fault == "due_before_invoice":
        printed["due_date"] = f"2026-{month:02d}-{max(1, day - 12):02d}"
    elif fault == "impossible_date":
        printed["invoice_date"] = "2026-02-31"
        printed["due_date"] = "2026-03-31"
    elif fault == "unsupported_currency":
        printed["currency"] = "GBP"
    elif fault == "missing_customer":
        printed["customer_name"] = None

    return printed, layout, fault


def render(p, layout):
    cur = p["currency"]
    d_inv = fmt_date(p["invoice_date"], layout) if p["invoice_date"] != "2026-02-31" else (
        "31 February 2026" if layout == 1 else ("31/02/2026" if layout == 2 else "2026-02-31"))
    d_due = fmt_date(p["due_date"], layout)
    rate_txt = "" if p["vat_rate"] is None else f" ({p['vat_rate'] * 100:g}%)"
    total_txt = "" if p["total"] is None else money(p["total"])
    num_line = "" if p["invoice_number"] is None else p["invoice_number"]
    cust = "" if p["customer_name"] is None else p["customer_name"]
    lines = []
    if layout == 0:
        lines += [p["vendor_name"].upper(), "INVOICE",
                  f"Invoice No: {num_line}", f"Date: {d_inv}", f"Due: {d_due}",
                  f"Bill to: {cust}", f"Currency: {cur}", "",
                  "Description | Qty | Unit price | Amount"]
        for it in p["line_items"]:
            lines.append(f"{it['description']} | {it['quantity']} | {money(it['unit_price'])} | {money(it['line_total'])}")
        lines += ["", f"Subtotal: {money(p['subtotal'])}", f"VAT{rate_txt}: {money(p['vat_amount'])}",
                  f"TOTAL DUE: {total_txt} {cur}"]
    elif layout == 1:
        lines += [f"TAX INVOICE {('#' + num_line) if num_line else ''}".strip(),
                  f"From: {p['vendor_name']}", f"To: {cust}",
                  f"Issued: {d_inv}", f"Payment due by: {d_due}", ""]
        for n, it in enumerate(p["line_items"], start=1):
            lines.append(f"{n}. {it['description']}: {it['quantity']} x {money(it['unit_price'])} = {money(it['line_total'])} {cur}")
        lines += ["", f"Net amount: {money(p['subtotal'])} {cur}",
                  f"VAT: {money(p['vat_amount'])} {cur}",
                  f"Amount payable: {total_txt} {cur}".replace("  ", " ")]
    else:
        lines += [f"{p['vendor_name']}", f"Invoice number: {num_line}",
                  f"Invoice date: {d_inv}", f"Payment due: {d_due}",
                  f"Customer: {cust}", f"All amounts in {cur}", ""]
        for it in p["line_items"]:
            lines.append(f"- {it['description']}, qty {it['quantity']}, unit {money(it['unit_price'])}, total {money(it['line_total'])}")
        lines += ["", f"Sub-total {money(p['subtotal'])}", f"VAT{rate_txt} {money(p['vat_amount'])}",
                  f"Grand total {total_txt}"]
    return "\n".join(lines)


def make_invoices(n=25):
    out = []
    for i in range(n):
        printed, layout, fault = build(i)
        out.append({"id": f"INV{i + 1:02d}", "text": render(printed, layout),
                    "expected": printed, "fault": fault,
                    "expected_flags": FAULT_RULES.get(fault, [])})
    return out


invoices = make_invoices()
json.dump(invoices, open("invoices.json", "w"), indent=1)
print(len(invoices), "invoices generated;", sum(1 for x in invoices if x["fault"]), "with a deliberate fault")
