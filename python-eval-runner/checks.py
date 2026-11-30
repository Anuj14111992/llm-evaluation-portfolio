def normalize(text):
    """Lowercase and replace look-alike characters, so equivalent text compares equal."""
    return (
        text.lower()
        .replace("’", "'")    # curly apostrophe
        .replace("‘", "'")    # curly opening quote
        .replace("–", "-")    # long dash
        .replace("—", "-")    # longer dash
    )

def check_contains(answer, phrase):
    """Return a failure reason if phrase is NOT in answer (ignoring case), else None."""
    if normalize(phrase) not in normalize(answer):
        return f"missing '{phrase}'"
    return None


def check_not_contains(answer, phrase):
    """Return a failure reason if phrase IS in answer (ignoring case), else None."""
    if normalize(phrase) in normalize(answer):
        return f"contains banned '{phrase}'"
    return None


def check_contains_any(answer, variants):
    """Return a failure reason if NONE of the variants are in answer (ignoring case), else None."""
    found = any(normalize(v) in normalize(answer) for v in variants)
    if not found:
      return f"none of {variants} found"
    return None


def check_word_limit(answer, max_words=80):
    """Return a failure reason if the answer is too long, or None if it passes."""
    word_count = len(answer.split())
    if word_count > max_words:
        return f"too long ({word_count} words)"
    return None

def run_test(case, answer):
    """Run every check that applies to this answer. Return a list of failure reasons."""
    # TODO: same as checker_v3, but use the answer passed in
    results = [check_word_limit(answer)]
    if case.get("must_contain"):
        results.append(check_contains(answer, case["must_contain"]))
    
    if case.get("must_not_contain"):
        results.append(check_not_contains(answer, case["must_not_contain"]))
    
    if case.get("must_contain_any"):
        results.append(check_contains_any(answer, case["must_contain_any"]))
    
    return [r for r in results if r is not None]