from flask import Flask, render_template, request
import json

from compiler.lexer import Lexer
from compiler.parser import Parser
from engine.interpreter import Interpreter

app = Flask(__name__)

with open("data/sample.json") as f:
    DATA = json.load(f)

history = []

samples = [
    "GET users",
    "GET users WHERE age > 20",
    "GET users WHERE city == \"London\"",
    "GET users SELECT name, age ORDER BY age DESC",
    "COUNT users WHERE age > 18",
    "AVG users.age",
    "GET users WHERE city IN (\"London\", \"Dubai\")",
    "GET products WHERE rating >= 4.5 ORDER BY rating DESC"
]


@app.route("/", methods=["GET", "POST"])
def home():
    result = None
    query = ""
    columns = []

    if request.method == "POST":
        query = request.form["query"]

        try:
            lexer = Lexer(query)
            tokens = lexer.tokenize()

            parser = Parser(tokens)
            ast = parser.parse()

            interpreter = Interpreter(ast, DATA)
            result = interpreter.run()
            if isinstance(result, (int, float, str)):
                result = [{"result": result}]

            elif isinstance(result, dict):
                result = [result]
            history.append(query)
            if len(history) > 5:
                history.pop(0)

            # ✅ build columns HERE (correct place)
            if isinstance(result, list) and len(result) > 0 and isinstance(result[0], dict):
                columns = list(result[0].keys())

        except Exception as e:
            result = str(e)

    return render_template(
        "index.html",
        result=result,
        query=query,
        history=history,
        samples=samples,
        columns=columns
    )


if __name__ == "__main__":
    print("Starting Flask server...")
    app.run(debug=True)