#!/usr/bin/env python3
"""Replay experimental Verify v4 without model calls or new common-model scores."""

import argparse
import json
from collections import Counter
from pathlib import Path

from evaluation.run_formal_experiment_v1 import DATA, OUT, case_key
from rag.gate_v4 import completion_request_id, verify_with_completion


ROOT = Path(__file__).resolve().parent
H10 = ('held1-9241-1::full', 0)


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def replay(decisions, include_requests):
    scenarios = [json.loads(line) for line in (DATA / 'scenarios.jsonl').read_text(
        encoding='utf-8').splitlines() if line.strip()]
    rows = []
    counts = Counter()
    for scenario in scenarios:
        for replicate in (0, 1):
            path = OUT / 'systems' / (case_key(scenario, replicate) + '.json')
            system = read_json(path)
            original = system['outputs']['span_verification']
            counts['scenario_runs'] += 1
            counts['v3_refusals'] += original['abstained']
            if system['gate_operational_error']:
                counts['v4_refusals'] += original['abstained']
                continue

            requests = []

            def judge(request):
                request_id = completion_request_id(request)
                requests.append((request_id, request))
                record = decisions.get(request_id, {})
                return record.get('decision')

            result = verify_with_completion(system['raw_draft'], system['audit'],
                                            scenario['evidence'], scenario['question'], judge)
            counts['v4_refusals'] += result['abstained']
            if not requests:
                if result != original:
                    raise RuntimeError(f'Unrelated output changed for {path.name}')
                continue

            request_id, request = requests[0]
            counts['recheck_candidates'] += 1
            counts['released_complete'] += not result['abstained'] and not result['partial_answer']
            counts['released_partial'] += not result['abstained'] and result['partial_answer']
            key = (scenario['scenario_id'], replicate)
            row = {
                'case': 'H10' if key == H10 else scenario['scenario_id'],
                'scenario_id': scenario['scenario_id'],
                'replicate': replicate + 1,
                'archived_v3_abstained': original['abstained'],
                'v4_abstained': result['abstained'],
                'v4_gate_reason': result['gate_reason'],
                'removed_claim_indices': result['removed_claim_indices'],
                'completion_recheck': result['completion_recheck'],
                'assessment_source': decisions.get(request_id, {}).get('source'),
            }
            if not result['abstained']:
                row['answer'] = result['answer']
            if include_requests:
                row['request'] = request
            rows.append(row)
    return {
        'scope': 'Exploratory replay with separate completion assessments. No new common-model scores.',
        'counts': dict(counts),
        'cases': rows,
        'model_calls': 0,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assessments', type=Path, default=ROOT / 'completion_assessments.json')
    parser.add_argument('--requests', action='store_true',
                        help='Show exact recheck requests without loading any saved decisions.')
    args = parser.parse_args()
    decisions = {} if args.requests else read_json(args.assessments)
    print(json.dumps(replay(decisions, args.requests), ensure_ascii=True, indent=2))


if __name__ == '__main__':
    main()
