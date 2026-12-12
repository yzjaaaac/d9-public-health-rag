"""Offline definitions extracted from the original audit_v2.py."""
from rag.pipeline import verify_structure

def gate_v2(draft, audit, hits):
    if not isinstance(audit, dict) or audit.get('answer_status') not in ['supported_answer', 'partial_answer', 'insufficient_evidence', 'unsupported_answer']:
        raise ValueError('missing answer-level status')
    verdicts = audit.get('verdicts', [])
    indices = [x.get('claim_index') for x in verdicts if isinstance(x, dict)]
    if (len(indices) != len(verdicts) or any(type(x) is not int for x in indices)
            or sorted(indices) != list(range(len(draft.get('claims', []))))
            or any(x.get('verdict') not in ('supported', 'unsupported', 'uncertain') for x in verdicts)):
        raise ValueError('invalid claim audit')
    kept = []
    for item in verdicts:
        claim = draft['claims'][item['claim_index']]
        probe = {'answer': claim.get('text'), 'abstained': False, 'claims': [claim]}
        if item['verdict'] == 'supported' and not verify_structure(probe, hits):
            kept.append(claim)
    refuse = bool(draft.get('abstained')) or audit['answer_status'] in ['insufficient_evidence', 'unsupported_answer'] or not kept
    return {'answer': 'The supplied evidence is insufficient to provide a fully supported answer to this question.' if refuse else ' '.join(x['text'] for x in kept),
            'abstained': refuse, 'claims': [] if refuse else kept,
            'partial_answer': not refuse and audit['answer_status'] == 'partial_answer',
            'auditor_answer_status': audit['answer_status'],
            'note': 'Model-generated audit; independent source/answer evaluation still pending.'}
