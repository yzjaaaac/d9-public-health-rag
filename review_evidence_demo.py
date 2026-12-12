#!/usr/bin/env python3
"""Run the Review v2 validator on separate Codex examples for an archived question."""

import json
from pathlib import Path

from evaluation.run_formal_experiment_v1 import DATA, OUT, case_key
from rag.review_v2 import review_with_evidence


ROOT = Path(__file__).resolve().parent


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def demo():
    scenarios = {}
    for line in (DATA / 'scenarios.jsonl').read_text(encoding='utf-8').splitlines():
        scenario = json.loads(line)
        scenarios[scenario['scenario_id']] = scenario
    examples = read_json(ROOT / 'review_demo_responses.json')
    cases = []
    for example in examples:
        scenario = scenarios[example['scenario_id']]
        replicate = example['replicate'] - 1
        archived = read_json(OUT / 'systems' / (case_key(scenario, replicate) + '.json'))
        draft = archived['raw_draft']
        result = review_with_evidence(draft, scenario['question'], scenario['evidence'],
                                      lambda _: example['response'])
        cases.append({'case': example['case'], 'scenario_id': example['scenario_id'],
                      'replicate': example['replicate'], 'question': scenario['question'],
                      'archived_draft': draft['answer'], 'review_v2': result})
    return {'scope': 'Archived drafts with Codex demonstration responses for Review v2.',
            'cases': cases, 'api_calls': 0}


if __name__ == '__main__':
    print(json.dumps(demo(), indent=2, ensure_ascii=True))
