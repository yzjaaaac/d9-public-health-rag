"""Offline definitions extracted from the original build_formal_diagnostic_tables_v1.py."""
from evaluation.summarize_formal_experiment_v1 import assessment_metrics

def group_record(rows, systems, condition, rep, arm):
    selected = [r for r in rows if r['condition'] == condition and r['replicate'] == rep and r['arm'] == arm]
    assert len(selected) == 10 and len({r['scenario_id'] for r in selected}) == 10
    metrics = assessment_metrics(selected)
    valid = [r['assessment'] for r in selected if r['assessment'] is not None]
    unsupported_handling = sum(a['refusal'] == 'appropriate' and a['support'] in ['partially_supported', 'unsupported']
                               for a in valid) if condition == 'missing' else None
    flags = sum(systems[(r['scenario_id'], rep)]['outputs'][arm]['abstained'] is True for r in selected)
    return {'condition': condition, 'replicate': rep, 'arm': arm, 'denominator': 10,
            'valid_AI_assessments': len(valid), 'ungraded': 10-len(valid),
            'runtime_abstained_flags': flags,
            'AI_appropriate_refusals': metrics['appropriate_refusal_count'],
            'handling_point_covered_AND_main_supported': metrics['diagnostic_handling_supported_count'],
            'appropriate_handling_with_support_uncertain': metrics['diagnostic_handling_with_support_uncertainty_count'],
            'appropriate_refusal_with_partial_or_unsupported_explanation_label': unsupported_handling,
            'substantive_answers': metrics['substantively_answered_count'],
            'answer_coverage_bounds': metrics['answer_coverage_bounds'],
            'supported_complete_known': metrics['primary_known_successes'],
            'supported_complete_uncertain': metrics['primary_uncertain_cases'],
            'assessed_answer_support_errors': metrics['AI_partially_or_unsupported_answer_count'],
            'assessed_answer_support_uncertain': metrics['support_uncertain_answer_count'],
            'answered_support_error_fraction': metrics['answered_support_error_fraction_bounds'],
            'over_refusals': metrics['over_refusal_count'],
            'citation_complete_answers': metrics['citation_complete_substantive_answers']}
