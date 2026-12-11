# QuickSpend API
#### Video Demo: <https://youtu.be/piX8lwvWmFQ>
#### Description:

**This is my final project for [CS50's Introduction to Programming with Python](https://cs50.harvard.edu/python/), for which I earned a [verified certificate](https://courses.edx.org/certificates/43edcb89703a409d937c7665dac20dfb).**

QuickSpend API is a small expense tracker built with Python and FastAPI. Instead of filling in forms, the user types a short sentence such as `coffee 4.50 food`, and the API turns it into a structured expense, saves it to a CSV file, and can later list, edit, delete or summarize the expenses. There is no frontend: FastAPI's built-in `/docs` page is used to try every endpoint.

I built the QuickSpend project that uses ideas from every week of the course: functions, conditionals and loops, exceptions, libraries, unit tests, file I/O, regular expressions and a class with a property and a setter. It also uses a few things from the last week, like `argparse`, constants, unpacking and comprehensions.

## Files

- **project.py**: the whole program. It holds `main`, the helper functions, the `Expense` class, the two request models, the FastAPI app, and the routes. Each route is only a few lines and calls a plain function.
- **test_project.py**: `pytest` tests for `parse_expense`, `validate_amount`, `Expense`, `summarize`, `save_expense`, `load_expenses`, `update_expense`, `update_amount` and `delete_expense`. Tests that touch files use pytest's `tmp_path`, so the real data file is never changed.
- **expenses.csv**: created automatically when the first expense is saved. Each row has the columns `id,name,amount,category`.
- **requirements.txt**: the libraries needed to run the project: `fastapi`, `uvicorn` and `pytest`.

## Functions and classes

- **parse_expense(text)** reads text in the form `<name> <amount> [category]` with a regular expression that has three groups. The name can have several words, the amount can have decimals, and the category is optional and defaults to `other`. It returns a dictionary with a lowercase name and category and a float amount. Text in the wrong format raises `ValueError("Invalid Format")`.
- **validate_amount(value)** converts a value to a float and raises `ValueError` if it is not a number or is zero or negative. The rule lives in this one function.
- **Expense** is a class with `__init__`, a `@property` for `amount`, a setter that calls `validate_amount`, `__str__` and `to_dict`. Because `__init__` assigns through the setter, an `Expense` with an invalid amount can never exist, and changing `expense.amount` later is validated too.
- **load_expenses(path)** reads the CSV into a list of dictionaries with an integer `id` and a float `amount`. A missing file returns an empty list, and a row with a broken or missing id or amount is skipped.
- **save_expense(path, expense)** gives the expense a new id (the highest existing id plus one), appends it to the CSV, writes the header only when the file is empty, and returns the saved row.
- **write_expenses(path, expenses)** rewrites the whole file. Editing and deleting use it, because a CSV row cannot be changed in place.
- **update_expense(path, expense_id, changes)** replaces a whole expense, using a new `Expense` built from the changes. It raises `KeyError` if the id does not exist.
- **update_amount(path, expense_id, amount)** changes only the amount. It builds an `Expense` from the stored row and assigns the new amount, so the setter validates it. The name and category stay as they were.
- **delete_expense(path, expense_id)** removes one expense and raises `KeyError` if the id does not exist.
- **summarize(expenses)** returns the total, the average, the total per category and the top category, rounded to two decimals. An empty list returns the same four keys with zero values, so callers never get a `KeyError`.
- **main()** uses `argparse` to read an optional `--port` (default 8000) and starts the server with `uvicorn`. It listens only on `127.0.0.1`, and it uses a custom log format that hides client addresses.

## How to run

```
pip install -r requirements.txt
python project.py --port 8001
```

Then open `http://127.0.0.1:8001/docs`. The endpoints are:

- `POST /expenses` with `{"text": "coffee 4.50 food"}` saves an expense and returns it with its id (status 201).
- `GET /expenses` returns all saved expenses.
- `GET /summary` returns the summary.
- `PUT /expenses/{id}` with `{"text": "taxi 15 transport"}` replaces the whole expense.
- `PATCH /expenses/{id}` with `{"amount": 15}` changes only the amount.
- `DELETE /expenses/{id}` removes an expense.

Bad text or a bad amount returns `400`, an unknown id returns `404`, and a request body of the wrong shape returns `422` from FastAPI itself. Run the tests with `pytest test_project.py`.

## Design choices

**Logic and routes are separate.** The routes only call plain functions, so every function can be tested with `pytest` without starting a server. The helper functions raise `ValueError` or `KeyError`, not HTTP errors, because they should not know about the web. The routes turn those errors into `400` and `404` responses.

**CSV instead of a database.** The data is a simple table, a CSV file needs no extra library, and it matches what the course taught about file I/O. A database would be better for many users, but it would be too much for a small project. A CSV file also cannot change one row in place, so editing and deleting load everything, change the list, and rewrite the file.

**The file path is a parameter.** Functions that use the file take a `path`, so tests can pass a temporary file. The routes pass the `FILE` constant.

**An id column.** Editing and deleting need a stable way to point at one expense, and a row number changes when rows are removed. The new id is the highest existing id plus one.

**PUT and PATCH.** `PUT` replaces the whole expense from a full text, while `PATCH` changes only the amount. `PATCH` is where building an `Expense` from the stored row is useful, since the name and category are kept.

**Names use letters only.** This keeps the regular expression simple and makes it clear where the name ends and the amount begins. A name like `7up` is rejected.

**Amounts must be positive.** An expense of zero or less makes no sense, so it is rejected.

**A tie goes to the first category.** If two categories have the same total, `max` returns the one that appeared first. I kept this default and documented it.

**The server stays on localhost.** `main()` binds to `127.0.0.1`, so only my own computer can reach the API, and the access log format leaves out client addresses so that they do not appear in screen recordings.

## Known limitations

The file is only written by the program. If it is edited by hand and a row is broken, that row is skipped when loading, and the highest id could be reused. If the highest id is deleted, the next expense reuses it. The program has no users or login, and it is not safe for many requests writing at the same time. These are acceptable for a small learning project.
