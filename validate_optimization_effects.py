#!/usr/bin/env python3
"""Run source-grounded, post-hoc comparisons for Review v2 and Verify v4 offline."""

import argparse
import copy
import json
from pathlib import Path

from evaluation.run_formal_experiment_v1 import DATA, OUT, case_key
from rag.pipeline import verify_structure
from rag.review_v2 import review_request, review_with_evidence
from replay_completion import replay as replay_verify


ROOT = Path(__file__).resolve().parent


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def read_scenarios():
    return {scenario['scenario_id']: scenario for scenario in
            map(json.loads, (DATA / 'scenarios.jsonl').read_text(encoding='utf-8').splitlines())}


def read_system(scenario, replicate):
    return read_json(OUT / 'systems' / (case_key(scenario, replicate - 1) + '.json'))


def build_pilot_response(revision, draft, saved_demo):
    if revision.get('use_existing_demo'):
        return copy.deepcopy(saved_demo)

    claims = [copy.deepcopy(draft['claims'][i]) for i in revision['keep']]
    if 'insert_first' in revision:
        first = revision['insert_first']
        citations = draft['claims'][first['cite_from_draft_claim']]['citations']
        claims.insert(0, {'text': first['text'], 'citations': copy.deepcopy(citations)})
    return {'abstained': not claims, 'claims': claims, 'changes': revision['changes'],
            'missing_information': revision.get('missing_information')}


def paired_review(scenarios):
    saved_demo = next(item['response'] for item in read_json(ROOT / 'review_demo_responses.json')
                      if item['case'] == 'H02' and item['replicate'] == 2)
    rows = []
    for item in read_json(ROOT / 'effect_review_cases.json'):
        scenario = scenarios[item['scenario_id']]
        system = read_system(scenario, item['replicate'])
        old = system['outputs']['ordinary_review']
        draft = system['raw_draft']
        new = review_with_evidence(draft, scenario['question'], scenario['evidence'],
                                   lambda request: build_pilot_response(item['revision'],
                                                                        request['draft'], saved_demo))
        old_issues = verify_structure(old, scenario['evidence'])
        for version, output in [('old', old), ('new', new)]:
            expected_action = 'abstention' if output['abstained'] else 'answer'
            if item[f'{version}_assessment']['action'] != expected_action:
                raise ValueError(f'{item["case"]}: assessed action does not match pilot output')
        rows.append({
            'case': item['case'], 'scenario_id': item['scenario_id'], 'replicate': item['replicate'],
            'condition': scenario['condition'], 'question': scenario['question'],
            'old': {'output': old, 'assessment': item['old_assessment'],
                    'literal_citation_errors': old_issues},
            'new': {'output': new, 'assessment': item['new_assessment'],
                    'literal_citation_errors': verify_structure(new, scenario['evidence'])},
        })
    return rows


def review_counts(rows, version):
    ratings = [row[version]['assessment'] for row in rows]
    answers = [rating for rating in ratings if rating['action'] == 'answer']
    return {
        'paired_runs': len(ratings),
        'substantive_answers': len(answers),
        'supported_and_complete_answers': sum(rating['support'] == 'supported'
                                               and rating['completion'] == 'complete' for rating in answers),
        'citation_complete_among_answers': sum(rating['citation'] == 'complete' for rating in answers),
        'appropriate_refusals': sum(rating['refusal'] == 'appropriate' for rating in ratings),
    }


def validate():
    rows = paired_review(read_scenarios())
    verify = replay_verify(read_json(ROOT / 'completion_assessments.json'), False)
    return {
        'scope': 'Post-hoc local validation of historical document QA. Clinical truth not evaluated.',
        'review': {
            'sampling': 'H01-H03 replication 2 for citation, scope and already-correct cases, plus one '
                        'missing and one underspecified control selected by scenario hash, replication 1.',
            'provenance': 'Actual archived ordinary Review vs Codex-authored v2 candidates. Both sides '
                          'scored against supplied evidence by the same Codex session, non-blind.',
            'old': review_counts(rows, 'old'), 'new': review_counts(rows, 'new'), 'cases': rows,
        },
        'verify': verify,
        'new_model_api_calls': 0,
    }


def export_requests(directory):
    directory.mkdir(parents=True, exist_ok=True)
    review_requests = []
    for scenario in read_scenarios().values():
        for replicate in (1, 2):
            system = read_system(scenario, replicate)
            review_requests.append({'scenario_id': scenario['scenario_id'], 'replicate': replicate,
                                    'payload': review_request(system['raw_draft'], scenario['question'],
                                                              scenario['evidence'])})
    verify_requests = [{'scenario_id': row['scenario_id'], 'replicate': row['replicate'],
                        'request_sha256': row['completion_recheck']['request_sha256'],
                        'payload': row['request']} for row in replay_verify({}, True)['cases']]
    for filename, requests in [('review_v2_requests.jsonl', review_requests),
                               ('verify_v4_completion_requests.jsonl', verify_requests)]:
        path = directory / filename
        with path.open('w', encoding='utf-8') as output:
            for request in requests:
                output.write(json.dumps(request, ensure_ascii=False) + '\n')
    return {'review_requests': len(review_requests), 'verify_completion_requests': len(verify_requests),
            'api_calls': 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--export-model-requests', type=Path, metavar='DIRECTORY',
                        help='Write separate follow-up request files without sending them.')
    args = parser.parse_args()
    result = (export_requests(args.export_model_requests) if args.export_model_requests else validate())
    print(json.dumps(result, ensure_ascii=True, indent=2))


if __name__ == '__main__':
    main()
