def calculate_score(name, correct, wrong):
    total = correct+ wrong

    if total == 0:
        score = 0
    else:
        score = (correct - wrong)

    return name, score