import csv
import io
import json

class Formatter:
    def table(self, rows):
        if not rows:
            return "No rows returned"

        if not isinstance(rows[0], dict):
            return str(rows)

        headers = list(rows[0].keys())

        widths = {}

        for h in headers:
            widths[h] = max(len(h), max(len(str(r.get(h, ''))) for r in rows))

        line = "+" + "+".join("-" * (widths[h] + 2) for h in headers) + "+"

        output = []
        output.append(line)

        header_row = "| " + " | ".join(h.ljust(widths[h]) for h in headers) + " |"
        output.append(header_row)
        output.append(line)

        for row in rows:
            row_text = "| " + " | ".join(str(row.get(h, '')).ljust(widths[h]) for h in headers) + " |"
            output.append(row_text)

        output.append(line)

        return "\n".join(output)

    def to_json(self, rows):
        return json.dumps(rows, indent=2)

    def to_csv(self, rows):
        if not rows:
            return ""

        output = io.StringIO()

        writer = csv.DictWriter(output, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

        return output.getvalue()