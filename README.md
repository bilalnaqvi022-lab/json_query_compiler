# JQL — JSON Query Language

A custom query language and engine for querying JSON data files like a database. JQL provides an SQL-like syntax with a complete pipeline: lexer → parser → AST → optimizer → interpreter, plus an interactive REPL, a one-shot CLI, and a Flask web interface.

---
ScreenShots
<p align="center">
  <img src="https://github.com/user-attachments/assets/abc7f365-c99b-49aa-9ad4-dbc899c7ec65" width="45%" />
  <img src="https://github.com/user-attachments/assets/83e4b298-0085-4f1a-8f77-8ee07fdf8489" width="45%" />
</p>

<p align="center">
  <img src="https://github.com/user-attachments/assets/866df1bd-c9a7-44b6-818e-6e09c66ed176" width="45%" />
  <img src="https://github.com/user-attachments/assets/6354c2b4-b16f-46f7-a9a9-e5a42f43bc37" width="45%" />
</p>

---
## Features

- **SQL-like syntax** tailored for JSON collections
- **Rich filtering** with `WHERE`, `AND`, `OR`, `NOT`, `IN`, `CONTAINS`, `BETWEEN`, `LIKE`
- **Projection** via `SELECT` with dot-path field access (`address.zip`)
- **Sorting** with `ORDER BY field ASC|DESC` (multi-field supported)
- **Aggregates**: `COUNT`, `SUM`, `AVG`, `MIN`, `MAX`
- **`DISTINCT`** deduplication
- **`LIMIT`** result slicing
- **Nested field access** across arbitrary depth (`profile.score`, `address.zip`)
- **Query caching** for repeated queries in the REPL
- **Execution timer** showing elapsed milliseconds
- **`EXPLAIN`** command to print the query execution plan
- **`schema`** command to inspect inferred collection types
- **Multiple output formats**: `table`, `json`, `csv`
- **Flask web UI** with query history and sample query shortcuts
- **Basic query optimizer** that removes duplicate conditions

---

## Project Structure

```
jql/
├── main.py                  # CLI entry point (one-shot, REPL, demo modes)
├── requirements.txt         # Python dependencies
├── data/
│   └── sample.json          # Sample dataset (users, products, orders)
├── compiler/
│   ├── lexer.py             # Tokenizer / scanner
│   ├── parser.py            # Recursive-descent parser → AST
│   ├── ast_nodes.py         # AST node definitions
│   └── optimizer.py         # Basic condition optimizer
├── engine/
│   ├── interpreter.py       # AST evaluator / query executor
│   ├── cache.py             # In-memory query result cache
│   ├── explain.py           # Execution plan builder
│   ├── indexer.py           # Field indexer (for future use)
│   ├── schema.py            # Schema inference from data
│   └── timer.py             # Execution timer
├── interface/
│   ├── repl.py              # Interactive REPL shell
│   ├── cli.py               # CLI helpers
│   ├── formatter.py         # Table / JSON / CSV output formatter
│   └── colors.py            # ANSI color constants
└── web/
    ├── app.py               # Flask web application
    ├── static/style.css     # Web UI styles
    └── templates/index.html # Web UI template
```

---

## Installation

**Requirements:** Python 3.10+

```bash
# Clone the repository
git clone <your-repo-url>
cd jql

# Install dependencies
pip install -r requirements.txt
```

The only runtime dependency is `flask` (for the web interface). The CLI and REPL run on the Python standard library alone.

---

## Usage

### Interactive REPL

```bash
python main.py
python main.py -f path/to/data.json
```

The REPL prompt shows the active data file:

```
jql(data/sample.json)> GET users WHERE age > 20
```

**REPL special commands:**

| Command | Description |
|---|---|
| `schema` | Infer and display collection field types |
| `EXPLAIN <query>` | Print the execution plan without running the query |
| `format table\|json\|csv` | Switch the output format |
| `exit` / `quit` | Exit the REPL |

### One-Shot Query

```bash
python main.py -q "GET users WHERE age > 20"
python main.py -q "AVG users.age" --format json
python main.py -q "GET users SELECT name, city" -f mydata.json --format csv
```

### Demo Mode

```bash
python main.py --demo
```

Runs 17 built-in queries showcasing every language feature.

### Web Interface

```bash
cd jql
python web/app.py
```

Open `http://127.0.0.1:5000` in your browser. The web UI includes a query editor, sample query shortcuts, query history, and tabular results.

---

## Query Language Reference

### GET — Retrieve Records

```
GET <collection>
GET <collection> SELECT <field>, <field>, ...
GET <collection> WHERE <condition>
GET <collection> SELECT <fields> WHERE <condition> ORDER BY <field> [ASC|DESC] LIMIT <n>
GET DISTINCT <collection>.<field>
```

### Aggregates

```
COUNT <collection> [WHERE <condition>]
SUM   <collection>.<field> [WHERE <condition>]
AVG   <collection>.<field> [WHERE <condition>]
MIN   <collection>.<field> [WHERE <condition>]
MAX   <collection>.<field> [WHERE <condition>]
```

### Operators

| Operator | Example |
|---|---|
| `==` | `WHERE city == "London"` |
| `!=` | `WHERE city != "Paris"` |
| `>` `<` `>=` `<=` | `WHERE age >= 18` |
| `IN` | `WHERE city IN ("London", "Dubai")` |
| `CONTAINS` | `WHERE email CONTAINS "gmail"` |
| `BETWEEN` | `WHERE age BETWEEN 20 AND 30` |
| `LIKE` | `WHERE email LIKE "%london%"` (supports `%` and `_` wildcards) |
| `NOT` | `WHERE NOT city == "Paris"` |
| `AND` / `OR` | `WHERE age > 20 AND city == "London"` |

### Dot-Path Field Access

Nested fields are accessed with `.` notation in both `SELECT` and `WHERE`:

```
GET users SELECT name, address.zip WHERE address.zip == "12345"
```

---

## Example Queries

```sql
-- All users
GET users

-- Filter with comparison
GET users WHERE age > 24

-- Projection + sorting
GET users SELECT name, city WHERE age >= 18 ORDER BY age ASC

-- Top 3 oldest users
GET users SELECT name, age ORDER BY age DESC LIMIT 3

-- Set membership
GET users WHERE city IN ("London", "Dubai")

-- Substring search
GET users WHERE email CONTAINS "example"

-- Range filter
GET users WHERE age BETWEEN 22 AND 28

-- Pattern match
GET users SELECT name, email WHERE email LIKE "%london%"

-- Negation
GET users WHERE NOT city == "Paris"

-- Compound condition
GET users WHERE age > 20 AND city == "London"

-- Distinct values
GET DISTINCT users.city

-- Aggregates
COUNT users WHERE age > 20
AVG users.age
SUM orders.total WHERE status == "delivered"
MAX products.price WHERE category == "Electronics"

-- Nested field access
GET users SELECT name, address.zip WHERE city == "London"
```

---

## Architecture

```
Query String
    │
    ▼
  Lexer          → Token stream (keywords, identifiers, operators, literals)
    │
    ▼
  Parser         → Abstract Syntax Tree (QueryNode / AggregateQueryNode)
    │
    ▼
  Optimizer      → Removes redundant / duplicate conditions
    │
    ▼
  Interpreter    → Evaluates AST against JSON data
    │             (filter → project → distinct → sort → limit)
    ▼
  Formatter      → Renders output as table / JSON / CSV
```

---

## Data Format

JQL operates on a JSON file where top-level keys are **collection names** and their values are **arrays of objects**:

```json
{
  "users": [
    { "id": 1, "name": "Alice", "age": 30, "city": "London", "email": "alice@example.com" }
  ],
  "products": [
    { "id": 1, "name": "Laptop", "price": 999.99, "category": "Electronics", "rating": 4.7 }
  ],
  "orders": [
    { "id": 1, "user_id": 1, "total": 149.99, "status": "delivered" }
  ]
}
```

---

## CLI Options

| Flag | Default | Description |
|---|---|---|
| `-q` / `--query` | — | Run a single query and exit |
| `-f` / `--file` | `data/sample.json` | JSON data file to query |
| `--format` | `table` | Output format: `table`, `json`, or `csv` |
| `--demo` | — | Run the built-in feature demo |

---

## Contributors

This project was built as a group assignment with module ownership split across four members:

- **Member 1** — Lexer (`compiler/lexer.py`)
- **Member 2** — Parser & AST nodes (`compiler/parser.py`, `compiler/ast_nodes.py`)
- **Member 3** — Interpreter / query engine (`engine/interpreter.py`)
- **Member 4** — CLI entry point, REPL, web interface, formatter (`main.py`, `interface/`, `web/`)

---

## License

This project is for academic/educational use.
