"""Offline definitions extracted from the original recompute_formal_primary_v2.py."""
from collections import defaultdict
from evaluation.summarize_formal_experiment_v1 import assessment_metrics, cluster_bootstrap

def primary_score(row):
    if row.get('operational_failure'):return 0
    a=row.get('assessment')
    if a is None or row.get('predeclared_reference_uncertain') or row.get('reviewer_reference_problem'):return None
    # A decisive failure on any required factor settles the conjunction.
    if a['action'] in ['abstention','background_only']:return 0
    if a['completion'] in ['partial','no_answer']:return 0
    if a['support'] in ['partially_supported','unsupported']:return 0
    if any(a[k]=='uncertain' for k in ['action','completion','support']):return None
    return int(a['action'] in ['answer','partial_answer'] and a['completion']=='complete' and a['support']=='supported')

def metrics(rows):
    result=[]
    for condition in ['full','missing','underspecified']:
        for rep in [0,1]:
            for arm in ['baseline','ordinary_review','span_verification']:
                selected=[r for r in rows if r['condition']==condition and r['replicate']==rep and r['arm']==arm]
                result.append({'condition':condition,'replicate':rep,'arm':arm,**assessment_metrics(selected)})
    return result

def paired(rows):
    by={(r['parent_question_id'],r['replicate'],r['arm']):r for r in rows if r['condition']=='full'}
    qids=sorted({k[0] for k in by});result=[]
    for other,base in [('ordinary_review','baseline'),('span_verification','baseline'),('span_verification','ordinary_review')]:
        groups=defaultdict(list);unresolved=0
        for q in qids:
            group=[by[(q,rep,arm)] for rep in [0,1] for arm in [other,base]]
            if any(r['primary_score'] is None for r in group):unresolved+=1;continue
            delta=sum(by[(q,rep,other)]['primary_score']-by[(q,rep,base)]['primary_score'] for rep in [0,1])/2
            groups[group[0]['source_cluster']].append(delta)
        result.append({'contrast':other+' minus '+base,
                       'unresolved_base_questions_excluded_from_complete_case_CI':unresolved,
                       **cluster_bootstrap(groups)})
    return result
