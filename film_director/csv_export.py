"""One CSV serializer for CLI and local editor."""
import csv
import io

from .continuity import shot_rows

def spreadsheet_safe(value):
    """Escape text that could be interpreted as an executable CSV formula."""
    if isinstance(value, str) and (
        value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t", "\r", "\n"))
    ):
        return "'" + value
    return value

def make_csv(plan):
    rows = shot_rows(plan)
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows({k: spreadsheet_safe(v) for k, v in row.items()} for row in rows)
    return buf.getvalue().encode("utf-8-sig")
