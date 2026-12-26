import csv
import os

FILENAME = "expenses.csv"
FIELDS = ["date", "amount", "category", "note"]


def load_expenses():
    expenses = []
    if os.path.exists(FILENAME):
        with open(FILENAME, "r") as f:
            reader = csv.DictReader(f)
            for row in reader:
                expenses.append({
                    "date": row["date"],
                    "amount": float(row["amount"]),
                    "category": row["category"],
                    "note": row["note"],
                })
    return expenses


def save_expenses(expenses):
    with open(FILENAME, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(expenses)


def add_expense(expenses):
    date = input("Date (YYYY-MM-DD): ")
    amount = float(input("Amount: "))
    category = input("Category: ")
    note = input("Note: ")
    expenses.append({
        "date": date,
        "amount": amount,
        "category": category,
        "note": note,
    })
    save_expenses(expenses)
    print("Expense added.")


def monthly_totals(expenses):
    month = input("Month (YYYY-MM): ")
    totals = {}
    for e in expenses:
        if e["date"].startswith(month):
            totals[e["category"]] = totals.get(e["category"], 0) + e["amount"]
    if not totals:
        print("No expenses for that month.")
        return
    for category, total in totals.items():
        print(f"{category}: {total:.2f}")
    print(f"Total: {sum(totals.values()):.2f}")


def main():
    expenses = load_expenses()
    while True:
        print("\n1. Add expense")
        print("2. Monthly totals by category")
        print("3. Quit")
        choice = input("Choose: ")
        if choice == "1":
            add_expense(expenses)
        elif choice == "2":
            monthly_totals(expenses)
        elif choice == "3":
            break
        else:
            print("Invalid choice.")


main()