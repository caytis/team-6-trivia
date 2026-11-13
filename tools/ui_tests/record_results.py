"""Retain a compact, portable execution record after a Playwright run.

Usage: python tools/ui_tests/record_results.py [output.json]
Run after test:ui, before its generated results are overwritten. Does not alter tests.
The default output is the Sprint 2 record; pass a new path for later runs so dated
results are kept (e.g. docs/sprint3/evidence/branded-edge-<date>.json).
"""
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]

if __name__ == '__main__':
    report = json.loads((ROOT / 'test-results/ui-results.json').read_text(encoding='utf-8'))
    rows = []

    def collect(suites):
        for suite in suites:
            for spec in suite.get('specs', []):
                for test in spec['tests']:
                    result = test['results'][-1]
                    error = result.get('error', {}).get('message', '')
                    infrastructure = 'browserType.launch: spawn UNKNOWN' in error
                    rows.append({
                        'id': spec['title'].split()[0], 'title': spec['title'],
                        'file': str(Path(spec['file']).relative_to(ROOT) if Path(spec['file']).is_absolute()
                                    else Path('tests/ui') / spec['file']).replace('\\', '/'),
                        'line': spec['line'], 'browser': test['projectName'],
                        'browserVersion': next((a.get('description')
                                                for a in result.get('annotations', []) + test.get('annotations', [])
                                                if a.get('type') == 'browser-version'), None),
                        'runnerStatus': result['status'],
                        'classification': 'Blocked' if infrastructure else ('Pass' if result['status'] == 'passed' else 'Fail'),
                        'durationMs': result['duration'],
                        'error': 'Firefox process launch failed: spawn UNKNOWN; Windows direct launch reports incorrect side-by-side configuration.' if infrastructure else error.split('Call log:')[0],
                    })
            collect(suite.get('suites', []))

    collect(report['suites'])
    payload = {
        'startTimeUTC': report['stats']['startTime'], 'durationMs': report['stats']['duration'],
        'runnerStats': report['stats'], 'os': platform.platform(),
        'python': platform.python_version(),
        'node': subprocess.check_output(['node', '--version'], text=True).strip(),
        'playwright': json.loads((ROOT / 'node_modules/@playwright/test/package.json').read_text())['version'],
        'baseline': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
        'sourceSHA256': {str(p.relative_to(ROOT)).replace('\\', '/'): hashlib.sha256(p.read_bytes()).hexdigest()
                         for p in sorted((ROOT / 'src').rglob('*'))
                         if p.is_file() and p.suffix in ('.py', '.js', '.html', '.css') and '__pycache__' not in p.parts},
        'executions': rows,
    }
    output = ROOT / (sys.argv[1] if len(sys.argv) > 1 else 'docs/sprint2/evidence/ui-results.json')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, indent=2) + '\n', encoding='utf-8')
    print(f'{len(rows)} browser executions recorded in {output.relative_to(ROOT)}')
