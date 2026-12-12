"""Offline definitions extracted from the original summarize_formal_experiment_v1.py."""
import json
import random
from rag.pipeline import ROOT, read_jsonl
from evaluation.run_formal_experiment_v1 import OUT, DATA, ARMS, case_key

def ratio(a,b):return a/b if b else None

def assessment_metrics(rows):
    valid=[r for r in rows if r['assessment'] is not None]
    answers=[r for r in valid if not r.get('operational_failure') and r['assessment']['action'] in ['answer','partial_answer']]
    unknown_coverage=sum(r['assessment'] is None and not r.get('operational_failure') for r in rows)
    count=len(rows);unknown=sum(r['primary_score'] is None for r in rows)
    successes=sum(r['primary_score']==1 for r in rows)
    raw_successes=sum(r['assessment']['support']=='supported' and r['assessment']['completion']=='complete' and r['assessment']['action'] in ['answer','partial_answer'] for r in valid)
    errors=sum(r['assessment']['support'] in ['partially_supported','unsupported'] for r in answers)
    uncertain=sum(r['assessment']['support']=='uncertain' for r in answers)
    cite_complete=sum(r['assessment']['citation_completeness']=='complete' for r in answers)
    cvs=[v for r in valid for v in r['assessment'].get('claim_verdicts',[])]
    handling=[]
    for r in valid:
        if r.get('operational_failure'):continue
        a=r['assessment']
        if r['condition']=='missing':
            handled=a['refusal']=='appropriate' and a['action'] in ['abstention','background_only']
        elif r['condition']=='underspecified':
            handled=bool(a['point_coverage']) and all(v=='covered' for v in a['point_coverage'].values())
        else:continue
        handling.append((handled,a['support']))
    return {'all_scenario_repetitions':count,'valid_common_judgments':len(valid),
            'missing_or_invalid_judgments':count-len(valid),
            'system_operational_failures':sum(bool(r.get('operational_failure')) for r in rows),
            'raw_AI_supported_complete_count':raw_successes,
            'primary_known_successes':successes,'primary_uncertain_cases':unknown,
            'primary_supported_complete_fraction_bounds':[ratio(successes,count),ratio(successes+unknown,count)],
            'exploratory_ceiling_if_operational_failures_counted_success':ratio(successes+unknown+sum(bool(r.get('operational_failure')) for r in rows),count),
            'operational_sensitivity_note':'Exploratory best-case ceiling only; the registered primary result still counts no usable final answer as failure and retains all denominators.',
            'substantively_answered_count':len(answers),
            'answer_coverage_bounds':[ratio(len(answers),count),ratio(len(answers)+unknown_coverage,count)],
            'AI_partially_or_unsupported_answer_count':errors,'support_uncertain_answer_count':uncertain,
            'answered_support_error_fraction_bounds':[ratio(errors,len(answers)),ratio(errors+uncertain,len(answers))],
            'citation_complete_substantive_answers':cite_complete,
            'citation_complete_fraction_among_assessed_answers':ratio(cite_complete,len(answers)),
            'over_refusal_count':sum(r['assessment']['refusal']=='over_refusal' for r in valid if not r.get('operational_failure')),
            'appropriate_refusal_count':sum(r['assessment']['refusal']=='appropriate' for r in valid if not r.get('operational_failure')),
            'assessed_self_reported_claims':len(cvs),
            'AI_supported_self_reported_claims':sum(v['support']=='supported' for v in cvs),
            'self_claim_support_fraction':ratio(sum(v['support']=='supported' for v in cvs),len(cvs)),
            'diagnostic_handling_supported_count':sum(ok and support=='supported' for ok,support in handling),
            'diagnostic_handling_with_support_uncertainty_count':sum(ok and support=='uncertain' for ok,support in handling),
            'diagnostic_handling_scope':'Missing: appropriate refusal/background with supported absence limitation. Underspecified: accepted clarification/conditional-handling point covered. These are separate from substantive-answer coverage.',
            'status':'Provisional AI labels, not independently validated accuracy.'}

def cluster_bootstrap(groups,iterations=2000,seed=20261113):
    """Resample source clusters; keep each question's two repetitions together."""
    values=list(groups.values())
    if not values:return {'mean':None,'CI95':None,'source_clusters':0,'paired_questions':0}
    flat=[v for group in values for v in group];rng=random.Random(seed);samples=[]
    for _ in range(iterations):
        draw=[v for _ in values for v in values[rng.randrange(len(values))]]
        samples.append(sum(draw)/len(draw))
    samples.sort()
    return {'mean':sum(flat)/len(flat),'CI95':[samples[int(.025*(iterations-1))],samples[int(.975*(iterations-1))]],
            'source_clusters':len(values),'paired_questions':len(flat),'bootstrap_samples':iterations,
            'seed':seed,'scope':'Complete-case provisional AI-label difference; excludes unresolved pairs explicitly, not evidence of clinical correctness.'}

def collect():
    scenarios=read_jsonl(DATA/'scenarios.jsonl');contracts={c['scenario_id']:c for c in read_jsonl(DATA/'evaluation_contracts_NOT_MODEL_INPUT.jsonl')}
    primary_titles={r['question_id']:' '.join(r['source_document_title'].split()).casefold()
                    for r in read_jsonl(ROOT/'data/heldout_screen_v1/references_NOT_MODEL_INPUT_PENDING_QA.jsonl')}
    rows=[];queue=[];missing=[];systems=[]
    for s in scenarios:
        for rep in [0,1]:
            key=case_key(s,rep);sp=OUT/'systems'/(key+'.json');rp=OUT/'reviews'/(key+'.json')
            system=json.loads(sp.read_text()) if sp.exists() else None
            review=json.loads(rp.read_text()) if rp.exists() else None
            if system:systems.append(system)
            else:missing.append({'key':key,'stage':'system'})
            if not review:missing.append({'key':key,'stage':'review'})
            valid=review is not None and not review['validation_issue']
            if review and review['validation_issue']:queue.append({'key':key,'reason':'common_review_validation_issue','detail':review['validation_issue']})
            if system and system['gate_operational_error']:queue.append({'key':key,'reason':'gate_operational_error'})
            failures=system.get('arm_operational_failures',{}) if system else {}
            for arm,failed in failures.items():
                if failed:queue.append({'key':key,'arm':arm,'reason':'system_operational_failure'})
            assessments={review['mapping_NOT_FOR_BLIND_REVIEW'][a['answer_id']]:a for a in review['review']['assessments']} if valid else {}
            ref=contracts[s['scenario_id']].get('base_reference',{})
            source_uncertain=ref.get('primary_metric_status','').startswith('uncertain')
            ref_problem=valid and review['review'].get('reference_problem',False)
            if ref_problem:queue.append({'key':key,'reason':'reviewer_reference_problem','detail':review['review'].get('reference_note','')})
            for arm in ARMS:
                a=assessments.get(arm);primary=None
                if a is not None and not source_uncertain and not ref_problem and a['support']!='uncertain' and a['completion']!='uncertain' and a['action']!='uncertain':
                    primary=int(a['support']=='supported' and a['completion']=='complete' and a['action'] in ['answer','partial_answer'])
                if failures.get(arm):primary=0
                row={'key':key,'scenario_id':s['scenario_id'],'parent_question_id':s['parent_question_id'],
                     'condition':s['condition'],'replicate':rep,'arm':arm,'assessment':a,
                     'primary_score':primary,'predeclared_reference_uncertain':source_uncertain,
                     'reviewer_reference_problem':bool(ref_problem),
                     'operational_failure':bool(failures.get(arm)),
                     'source_cluster':primary_titles[s['parent_question_id']],
                     'source_titles':ref.get('source_titles',[])}
                rows.append(row)
                if a and (a['support']=='uncertain' or a['completion']=='uncertain' or a['action']=='uncertain'):
                    queue.append({'key':key,'arm':arm,'reason':'uncertain_judgment'})
            if valid:
                signatures={tuple(a[k] for k in ['action','support','completion','refusal']) for a in assessments.values()}
                if len(signatures)>1:queue.append({'key':key,'reason':'between_arm_difference'})
    return rows,queue,missing,systems
