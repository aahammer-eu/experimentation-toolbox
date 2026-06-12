"""Print per-assertion failure reasons from a promptfoo results JSON."""

import json
import sys

results_path = sys.argv[1] if len(sys.argv) > 1 else 'evals/results.json'
results = json.load(open(results_path))['results']['results']
failed_results = [result for result in results if not result.get('success')]

if not failed_results:
    print('all passed')
for result in failed_results:
    print('FAIL:', result['testCase'].get('description', '?'))
    component_results = (result.get('gradingResult') or {}).get('componentResults', [])
    for component in component_results:
        if not component.get('pass'):
            print('  -', component.get('reason', '?'))
