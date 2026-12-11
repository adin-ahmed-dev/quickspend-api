import argparse
import copy
import csv
import re

import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from uvicorn.config import LOGGING_CONFIG

app = FastAPI()

FILE = "expenses.csv"
FIELDS = ["id", "name", "amount", "category"]

class ExpenseIn(BaseModel):
    text: str

class AmountIn(BaseModel):
    amount: float

class Expense():
    def __init__(self, name, amount, category="other"):
        self.name = name
        self.amount = amount
        self.category = category

    @property
    def amount(self):
        return self._amount

    @amount.setter
    def amount(self, value):
        self._amount = validate_amount(value)

    def __str__(self):
        return f"{self.name}: {self.amount:.2F} ({self.category})"

    def to_dict(self):
        return {"name": self.name, "amount": self.amount, "category": self.category}

def main():
    parser = argparse.ArgumentParser(description="Expense Tracker API")
    parser.add_argument("--port", type=int, default=8000, help="port to run the server on")
    args = parser.parse_args()

    log_config = copy.deepcopy(LOGGING_CONFIG)
    log_config["formatters"]["access"]["fmt"] = '%(levelprefix)s "%(request_line)s" %(status_code)s'

    uvicorn.run(app, host="127.0.0.1", port=args.port, log_config=log_config)

def parse_expense(text):
    pattern = r"([A-Za-z]+(?:\s+[A-Za-z]+)*)\s+(\d+(?:\.\d+)?)(?:\s+([A-Za-z]+))?"
    match = re.fullmatch(pattern, text.strip())
    if not match:
        raise ValueError("Invalid Format")
    name, amount, category = match.groups()
    if category is None:
        category = "other"
    expense = Expense(name.lower(), amount, category.lower())
    return expense.to_dict()

def validate_amount(value):
    try:
        amount = float(value)
    except ValueError:
        raise ValueError("Amount must be a number")
    if amount <=0:
        raise ValueError("Amount must be positive")
    return amount

def load_expenses(path):
    expenses = []
    try:
        with open(path) as file:
            reader = csv.DictReader(file)
            for row in reader:
                try:
                    expense_id = int(row["id"])
                    amount = float(row["amount"])
                except (ValueError, TypeError, KeyError):
                    continue
                expenses.append({"id": expense_id, "name": row["name"], "amount": amount, "category": row["category"]})
    except FileNotFoundError:
        return []
    return expenses

def write_expenses(path, expenses):
    with open(path, "w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(expenses)

def save_expense(path, expense):
    expenses = load_expenses(path)
    new_id = max((i["id"] for i in expenses), default=0) + 1
    expense = {"id": new_id, **expense}

    with open(path, "a", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        if file.tell() == 0:
            writer.writeheader()
        writer.writerow(expense)
    return expense

def update_expense(path, expense_id, changes):
    expenses = load_expenses(path)
    for i, current in enumerate(expenses):
        if current["id"] == expense_id:
            expense = Expense(changes["name"], changes["amount"], changes["category"])
            expenses[i] = {"id": expense_id, **expense.to_dict()}
            write_expenses(path, expenses)
            return expenses[i]
    raise KeyError(expense_id)

def update_amount(path, expense_id, amount):
    expenses = load_expenses(path)
    for i, current in enumerate(expenses):
        if current["id"] == expense_id:
            expense = Expense(current["name"], current["amount"], current["category"])
            expense.amount = amount
            expenses[i] = {"id": expense_id, **expense.to_dict()}
            write_expenses(path, expenses)
            return expenses[i]
    raise KeyError(expense_id)

def delete_expense(path, expense_id):
    expenses = load_expenses(path)
    remaining = [e for e in expenses if e["id"] != expense_id]
    if len(remaining) == len(expenses):
        raise KeyError(expense_id)
    write_expenses(path, remaining)

def summarize(expenses):
    if not expenses:
        return {"total": 0, "average": 0, "by_category": {}, "top_category": None}
    total = 0
    by_category = {}
    for expense in expenses:
        total += expense["amount"]
        category = expense["category"]
        by_category[category] = by_category.get(category, 0) + expense["amount"]

    average = total / len(expenses)
    top_category = max(by_category, key=by_category.get)
    return {"total": round(total, 2), "average": round(average, 2), "by_category": {c: round(v, 2) for c, v in by_category.items()}, "top_category": top_category}

@app.post("/expenses", status_code=201)
def add_expense(item: ExpenseIn):
    try:
        expense = parse_expense(item.text)
    except ValueError as e:
        raise HTTPException(status_code = 400, detail=str(e))
    return save_expense(FILE, expense)

@app.get("/expenses")
def get_expenses():
    return load_expenses(FILE)

@app.get("/summary")
def get_summary():
    return summarize(load_expenses(FILE))

@app.put("/expenses/{expense_id}")
def edit_expense(expense_id: int, item: ExpenseIn):
    try:
        expense = parse_expense(item.text)
        return update_expense(FILE, expense_id, expense)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except KeyError:
        raise HTTPException(status_code=404, detail="Expense not found")

@app.patch("/expenses/{expense_id}")
def change_amount(expense_id: int, item: AmountIn):
    try:
        return update_amount(FILE, expense_id, item.amount)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except KeyError:
        raise HTTPException(status_code=404, detail="Expense not found")

@app.delete("/expenses/{expense_id}")
def remove_expense(expense_id: int):
    try:
        delete_expense(FILE, expense_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Expense not found")
    return {"deleted": expense_id}


if __name__ == "__main__":
    main()
