"""Reproduce source class counts and sprint defect counts without dependencies."""
import ast
import csv
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def class_counts():
    tree = ast.parse((ROOT / 'src/backend/trivia/models.py').read_text())
    print('| Class | Declared fields | Declared methods |')
    print('|---|---:|---:|')
    for node in tree.body:
        if not isinstance(node, ast.ClassDef):
            continue
        fields = sum(isinstance(n, ast.Assign) and isinstance(n.value, ast.Call)
                     and isinstance(n.value.func, ast.Attribute)
                     and isinstance(n.value.func.value, ast.Name)
                     and n.value.func.value.id == 'models' for n in node.body)
        methods = sum(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) for n in node.body)
        if fields or methods:
            print(f'| {node.name} | {fields} | {methods} |')


def defect_counts():
    with (ROOT / 'docs/sprint2/bugs.csv').open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    seen = set()
    counts = Counter()
    for row in rows:
        bug_id = row['bug_id']
        if bug_id in seen:
            raise ValueError(f'Duplicate bug: {bug_id}')
        seen.add(bug_id)
        sprint = int(row['discovery_sprint'])
        classification = row['classification']
        if sprint not in range(1, 5) or classification not in ('refactored', 'non-refactored', 'mixed', 'unknown'):
            raise ValueError(f'Invalid classification/sprint: {bug_id}')
        if not row['classification_evidence'] or not row['affected_code']:
            raise ValueError(f'Missing evidence/scope: {bug_id}')
        counts[sprint, classification] += 1
    print('| Sprint | Total recorded | Refactored | Non-refactored | Mixed | Unknown |')
    print('|---|---:|---:|---:|---:|---:|')
    # Only Sprints 1 and 2 have collected records; future measurements stay blank.
    for sprint in range(1, 5):
        if sprint > 2:
            print(f'| {sprint} | | | | | |')
            continue
        values = [counts[sprint, c] for c in ('refactored', 'non-refactored', 'mixed', 'unknown')]
        print(f'| {sprint} | {sum(values)} | ' + ' | '.join(map(str, values)) + ' |')
    totals = [sum(counts[s, c] for s in (1, 2)) for c in ('refactored', 'non-refactored', 'mixed', 'unknown')]
    print(f'| Recorded total | {sum(totals)} | ' + ' | '.join(map(str, totals)) + ' |')


if __name__ == '__main__':
    class_counts()
    print()
    defect_counts()
