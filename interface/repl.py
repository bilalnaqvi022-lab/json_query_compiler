import json

from compiler.lexer import Lexer
from compiler.parser import Parser
from compiler.optimizer import Optimizer

from engine.interpreter import Interpreter
from engine.cache import QueryCache
from engine.timer import ExecutionTimer
from engine.explain import ExplainPlan
from engine.schema import SchemaInspector

from interface.formatter import Formatter


class REPL:
    def __init__(self, filename="data/sample.json"):
        self.filename = filename
        self.format = "table"
        self.cache = QueryCache()

        with open(filename) as f:
            self.data = json.load(f)

    def run(self):
        print("JQL Advanced Engine")
        print("Type 'help' for commands")

        while True:
            query = input(f"jql({self.filename})> ")

            if query.lower() in ["exit", "quit"]:
                break

            if query == "schema":
                self.show_schema()
                continue

            if query.startswith("format "):
                self.format = query.split()[1]
                print(f"Format changed to {self.format}")
                continue

            if query.startswith("EXPLAIN "):
                actual = query.replace("EXPLAIN ", "", 1)
                self.explain(actual)
                continue

            self.execute(query)

    def explain(self, query):
        lexer = Lexer(query)
        tokens = lexer.tokenize()

        parser = Parser(tokens)
        ast = parser.parse()

        planner = ExplainPlan()

        plan = planner.build(ast)

        print("Execution Plan")
        print("----------------")

        for i, step in enumerate(plan, start=1):
            print(f"{i}. {step}")

    def show_schema(self):
        inspector = SchemaInspector()
        schema = inspector.infer_schema(self.data)

        for collection, fields in schema.items():
            print(f"\n{collection}")

            for field, dtype in fields.items():
                print(f"  ├── {field}: {dtype}")

    def execute(self, query):
        cached = self.cache.get(query)

        if cached:
            print("Cache hit")
            print(cached)
            return

        timer = ExecutionTimer()
        timer.start()

        lexer = Lexer(query)
        tokens = lexer.tokenize()

        parser = Parser(tokens)
        ast = parser.parse()

        optimizer = Optimizer()
        ast = optimizer.optimize(ast)

        interpreter = Interpreter(ast, self.data)

        result = interpreter.run()

        timer.stop()

        formatter = Formatter()

        if self.format == "json":
            output = formatter.to_json(result)
        elif self.format == "csv":
            output = formatter.to_csv(result)
        else:
            output = formatter.table(result)

        self.cache.set(query, output)

        print(output)
        print(f"Execution time: {timer.elapsed_ms()} ms")