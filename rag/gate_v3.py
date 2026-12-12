"""Conservative gate revision. Does not claim to solve semantic completion.

If any self-reported claim is removed, do not emit residual background as a
complete answer. Keep the audited claim-composition policy, not the unaudited
original prose, so assertions absent from claims are never newly reintroduced.
"""
from rag.audit_v2 import gate_v2
from rag.pipeline import verify_structure


def gate_v3(draft, audit, hits):
    # Reuse v2's audit index/schema validation, literal checks and refusal guard.
    previous = gate_v2(draft, audit, hits)
    bad = []
    for item in audit['verdicts']:
        i = item['claim_index']
        claim = draft['claims'][i]
        probe = {'answer': claim.get('text'), 'abstained': False, 'claims': [claim]}
        if item['verdict'] != 'supported' or verify_structure(probe, hits):
            bad.append(i)
    status = audit['answer_status']
    if previous['abstained']:
        return {**previous, 'partial_answer': None, 'gate_revision': 'v3',
            'gate_reason': 'original_refusal_or_answer_audit_refusal_or_no_valid_claims',
            'removed_claim_indices': bad, 'completion_status': 'no_substantive_answer',
            'semantic_completion_independently_verified': False}
    if bad or status == 'partial_answer':
        return {'answer': 'The verification step could not retain a sufficiently complete answer. A reliable answer requires further checking.',
            'abstained': True, 'claims': [], 'partial_answer': None, 'gate_revision': 'v3',
            'gate_reason': 'claim_removal_or_partial_draft_requires_completion_recheck',
            'removed_claim_indices': bad, 'auditor_answer_status': status,
            'completion_status': 'verification_incomplete_not_proof_source_lacks_answer',
            'semantic_completion_independently_verified': False,
            'note': 'Conservative refusal after verification loss; does not establish that the evidence is insufficient.'}
    return {**previous, 'partial_answer': None, 'gate_revision': 'v3',
        'gate_reason': 'all_self_reported_claims_retained', 'removed_claim_indices': [],
        'completion_status': 'all_claims_retained_semantic_task_completion_not_independently_verified',
        'semantic_completion_independently_verified': False}
