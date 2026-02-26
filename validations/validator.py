from datetime import datetime, date


def proper_text_case(string_value):
    if string_value and string_value.strip():
        after_trim = string_value.strip()
        words = after_trim.split()
        new_string = []
        for w in words:
            first = w[0]  # First letter
            rest = w[1:]  # Rest of the letters
            new_string.append(first.upper() + rest)
        return " ".join(new_string)
    return ""


def convert_str_to_date(date_str: str) -> date:
    try:
        return datetime.strptime(date_str, "%Y-%m-%d").date()  # Adjust format if needed
    except ValueError:
        raise ValueError("Incorrect date format, should be YYYY-MM-DD")
