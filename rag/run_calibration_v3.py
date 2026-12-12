"""Offline definitions extracted from the original run_calibration_v3.py."""
from rag.pipeline import audit_payload

def v2_audit_payload(draft, hits, question):
    payload = audit_payload(draft, hits)
    payload['question'] = question
    payload['system'] += (' Audit the ENTIRE answer text, including assertions omitted from claims. '
        'Check whether it actually answers this exact question, rather than merely stating related facts. '
        'Retain uncertainty/age/population boundaries. Absence of a condition in a truncated passage is not proof that the condition never applies. '
        'Return JSON {"verdicts":[{"claim_index":0,"verdict":"supported","explanation":"..."}], '
        '"answer_status":"supported_answer|partial_answer|insufficient_evidence|unsupported_answer", '
        '"answer_explanation":"...", "omitted_assertions":[]}. '
        'Use one of those four literal answer_status values. An unsupported definite conclusion, even with otherwise true background claims, is unsupported_answer. '
        'When the answer explicitly acknowledges that key evidence is missing, use insufficient_evidence. Include every claim exactly once.')
    return payload
