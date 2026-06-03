"""
========================================================
 JQL — Entry Point / CLI
 Member 4 Contribution
========================================================
 Two usage modes:
   1. One-shot  →  python main.py --query "GET users WHERE age > 20"
   2. REPL      →  python main.py            (interactive shell)

 Options
 ────────
   -q / --query   JQL query string (enables one-shot mode)
   -f / --file    Path to JSON data file  (default: sample.json)
   --format       Output format: table | json | csv  (default: table)
   --demo         Run a built-in demo of all language features
========================================================
"""

import argparse
import json
import sys

from compiler.lexer       import Lexer,        LexerError
from compiler.parser     import Parser,       ParseError
from engine.interpreter import Interpreter,  QueryError
from interface.formatter   import Formatter
from interface.repl        import REPL
from interface.colors import CYAN, YELLOW, GREEN, RED, BOLD, DIM

# ── one-shot execution ────────────────────────────────────────────────────────

def run_once(query: str, data_file: str, output_format: str):
    try:
        with open(data_file) as fh:
            data = json.load(fh)
    except FileNotFoundError:
        print(f"Error: data file '{data_file}' not found.")
        sys.exit(1)
    except json.JSONDecodeError as exc:
        print(f"Error: invalid JSON in '{data_file}' — {exc}")
        sys.exit(1)

    try:
        tokens = Lexer(query).tokenize()
        ast    = Parser(tokens).parse()
        result = Interpreter(ast, data).run()
    except (LexerError, ParseError, QueryError) as exc:
        print(f"Error: {exc}")
        sys.exit(1)

    formatter = Formatter()

    if output_format == 'json':
        print(formatter.to_json(result))
    elif output_format == 'csv':
        print(formatter.to_csv(result))
    else:
        print(formatter.table(result))


# ── demo mode ─────────────────────────────────────────────────────────────────

DEMO_QUERIES = [
    ("Basic GET",
     "GET users"),
    ("WHERE with comparison (>)",
     "GET users WHERE age > 24"),
    ("SELECT specific fields",
     "GET users SELECT name, city WHERE age >= 18 ORDER BY age ASC"),
    ("ORDER BY descending + LIMIT",
     "GET users SELECT name, age ORDER BY age DESC LIMIT 3"),
    ("IN operator",
     'GET users WHERE city IN ("London", "Dubai")'),
    ("CONTAINS (substring match)",
     'GET users WHERE email CONTAINS "example"'),
    ("BETWEEN",
     "GET users WHERE age BETWEEN 22 AND 28"),
    ("LIKE (pattern)",
     'GET users SELECT name, email WHERE email LIKE "%london%"'),
    ("NOT operator",
     "GET users WHERE NOT city == \"Paris\""),
    ("Compound AND / OR",
     'GET users WHERE age > 20 AND city == "London"'),
    ("DISTINCT cities",
     "GET DISTINCT users.city"),
    ("COUNT aggregate",
     "COUNT users WHERE age > 20"),
    ("AVG aggregate",
     "AVG users.age"),
    ("SUM aggregate",
     "SUM orders.total WHERE status == \"delivered\""),
    ("MAX aggregate",
     "MAX products.price WHERE category == \"Electronics\""),
    ("Nested field access",
     "GET users SELECT name, address.zip WHERE city == \"London\""),
    ("Products: rating filter",
     "GET products WHERE rating >= 4.5 ORDER BY rating DESC"),
]

RESET = "\033[0m"

def clr(text, style=""):
    return f"{style}{text}{RESET}"

def run_demo(data_file: str):
    try:
        with open(data_file) as fh:
            data = json.load(fh)
    except FileNotFoundError:
        print(f"Error: '{data_file}' not found.")
        sys.exit(1)

    print(clr("\n  ══  JQL Feature Demo  ══\n", CYAN + BOLD))

    formatter = Formatter()

    for label, query in DEMO_QUERIES:
        print(clr(f"  ▶  {label}", YELLOW + BOLD))
        print(clr(f"     {query}", DIM))

        try:
            tokens = Lexer(query).tokenize()
            ast    = Parser(tokens).parse()
            result = Interpreter(ast, data).run()

            print(formatter.table(result))

        except Exception as exc:
            print(clr(f"  ✗  {exc}\n", RED))

    print(clr("  ══  End of demo  ══\n", CYAN + BOLD))


# ── CLI argument parsing ──────────────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser(
        prog='jql',
        description='JSON Query Language — query JSON files like a database.',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
examples:
  python main.py                                    launch interactive REPL
  python main.py -f mydata.json                     REPL with pre-loaded file
  python main.py -q "GET users WHERE age > 20"      one-shot query
  python main.py -q "AVG users.age" --format json   one-shot, JSON output
  python main.py --demo                             run the built-in feature demo
        """,
    )
    ap.add_argument('-q', '--query',  help='JQL query string (non-interactive mode)')
    ap.add_argument('-f', '--file',   default='data/sample.json', help='JSON data file (default: /data/sample.json)')
    ap.add_argument('--format',       choices=['table', 'json', 'csv'], default='table')
    ap.add_argument('--demo',         action='store_true', help='Run built-in feature demo')
    args = ap.parse_args()

    if args.demo:
        run_demo(args.file)
    elif args.query:
        run_once(args.query, args.file, args.format)
    else:
        REPL(data_file=args.file, output_format=args.format).run()


if __name__ == '__main__':
    main()
