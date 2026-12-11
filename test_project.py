import pytest

from project import (
    Expense,
    parse_expense,
    validate_amount,
    summarize,
    save_expense,
    load_expenses,
    update_expense,
    update_amount,
    delete_expense,
)


def test_parse_expense():
    assert parse_expense("coffee 4.50 food") == {"name": "coffee", "amount": 4.5, "category": "food"}
    assert parse_expense("taxi 12") == {"name": "taxi", "amount": 12.0, "category": "other"}
    assert parse_expense("  Ice Cream 3 Food ") == {"name": "ice cream", "amount": 3.0, "category": "food"}

    with pytest.raises(ValueError):
        parse_expense("")
    with pytest.raises(ValueError):
        parse_expense("coffee abc food")
    with pytest.raises(ValueError):
        parse_expense("coffee -5 food")
    with pytest.raises(ValueError):
        parse_expense("coffee 0 food")
    with pytest.raises(ValueError):
        parse_expense("4.50 food")


def test_validate_amount():
    assert validate_amount("4.50") == 4.5
    assert validate_amount(12) == 12.0

    with pytest.raises(ValueError):
        validate_amount("abc")
    with pytest.raises(ValueError):
        validate_amount(0)
    with pytest.raises(ValueError):
        validate_amount(-3)


def test_expense():
    expense = Expense("coffee", "4.5", "food")
    assert expense.amount == 4.5
    assert str(expense) == "coffee: 4.50 (food)"
    assert expense.to_dict() == {"name": "coffee", "amount": 4.5, "category": "food"}

    with pytest.raises(ValueError):
        Expense("coffee", 0)
    with pytest.raises(ValueError):
        expense.amount = -3


def test_summarize():
    assert summarize([]) == {"total": 0, "average": 0, "by_category": {}, "top_category": None}

    expenses = [
        {"name": "coffee", "amount": 4.5, "category": "food"},
        {"name": "taxi", "amount": 12.0, "category": "transport"},
        {"name": "lunch", "amount": 7.5, "category": "food"},
    ]
    result = summarize(expenses)
    assert result["total"] == 24.0
    assert result["average"] == 8.0
    assert result["by_category"] == {"food": 12.0, "transport": 12.0}
    assert result["top_category"] == "food"


def test_load_expenses(tmp_path):
    path = tmp_path / "expenses.csv"

    assert load_expenses(path) == []

    path.write_text(
        "id,name,amount,category\n"
        "1,coffee,4.5,food\n"
        "2,taxi,12.0,transport\n"
    )

    assert load_expenses(path) == [
        {"id": 1, "name": "coffee", "amount": 4.5, "category": "food"},
        {"id": 2, "name": "taxi", "amount": 12.0, "category": "transport"},
    ]

    path.write_text(
        "id,name,amount,category\n"
        "1,coffee,4.5,food\n"
        "2,broken,abc,food\n"
        "3,taxi,12.0,transport\n"
    )

    result = load_expenses(path)
    assert len(result) == 2
    assert result[0]["id"] == 1
    assert result[1]["id"] == 3


def test_save_expense(tmp_path):
    path = tmp_path / "expenses.csv"

    first = save_expense(path, {"name": "coffee", "amount": 4.5, "category": "food"})
    second = save_expense(path, {"name": "taxi", "amount": 12.0, "category": "transport"})

    assert first["id"] == 1
    assert second["id"] == 2

    lines = path.read_text().splitlines()
    assert lines[0] == "id,name,amount,category"
    assert len(lines) == 3
    assert lines[1] == "1,coffee,4.5,food"
    assert lines[2] == "2,taxi,12.0,transport"


def test_update_expense(tmp_path):
    path = tmp_path / "expenses.csv"
    save_expense(path, {"name": "coffee", "amount": 4.5, "category": "food"})
    save_expense(path, {"name": "taxi", "amount": 12.0, "category": "transport"})
    save_expense(path, {"name": "lunch", "amount": 7.5, "category": "food"})

    updated = update_expense(path, 2, {"name": "taxi", "amount": 15.0, "category": "transport"})
    assert updated == {"id": 2, "name": "taxi", "amount": 15.0, "category": "transport"}

    result = load_expenses(path)
    assert len(result) == 3
    assert result[0]["amount"] == 4.5
    assert result[1]["amount"] == 15.0
    assert result[2]["amount"] == 7.5

    with pytest.raises(ValueError):
        update_expense(path, 1, {"name": "coffee", "amount": -5, "category": "food"})
    assert load_expenses(path)[0]["amount"] == 4.5

    with pytest.raises(KeyError):
        update_expense(path, 99, {"name": "x", "amount": 1.0, "category": "other"})


def test_update_amount(tmp_path):
    path = tmp_path / "expenses.csv"
    save_expense(path, {"name": "coffee", "amount": 4.5, "category": "food"})
    save_expense(path, {"name": "taxi", "amount": 12.0, "category": "transport"})

    updated = update_amount(path, 2, 15)
    assert updated == {"id": 2, "name": "taxi", "amount": 15.0, "category": "transport"}

    result = load_expenses(path)
    assert result[0]["amount"] == 4.5
    assert result[1]["amount"] == 15.0

    with pytest.raises(ValueError):
        update_amount(path, 2, -5)
    assert load_expenses(path)[1]["amount"] == 15.0

    with pytest.raises(KeyError):
        update_amount(path, 99, 5)


def test_delete_expense(tmp_path):
    path = tmp_path / "expenses.csv"
    save_expense(path, {"name": "coffee", "amount": 4.5, "category": "food"})
    save_expense(path, {"name": "taxi", "amount": 12.0, "category": "transport"})
    save_expense(path, {"name": "lunch", "amount": 7.5, "category": "food"})

    delete_expense(path, 2)
    assert [e["id"] for e in load_expenses(path)] == [1, 3]

    new = save_expense(path, {"name": "tea", "amount": 1.5, "category": "other"})
    assert new["id"] == 4

    with pytest.raises(KeyError):
        delete_expense(path, 99)
