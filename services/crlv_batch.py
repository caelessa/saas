import re
import unicodedata
from datetime import date


def exercise(text):
    text = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode().upper()
    # Only explicit exercise labels or a plate followed by its exercise.
    values = re.findall(r'\bEXERCICIO\s*[:\-]?\s*(20\d{2})\b', text)
    if not values:
        values = re.findall(r'\b[A-Z]{3}\d[A-Z0-9]\d{2}[ \t]+(20\d{2})\b', text)
    years = {int(v) for v in values}
    return next(iter(years)) if len(years) == 1 and all(2000 <= y <= date.today().year + 1 for y in years) else None
