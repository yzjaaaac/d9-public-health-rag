"""Frozen adapters for the planned formal comparison; no API calls here."""
from rag.pipeline import generation_payload
from rag.quote_locator_v2 import recover_source_quotes
from rag.run_devset_experiment_v1 import ordinary_payload
from rag.run_calibration_v3 import v2_audit_payload
from rag.gate_v3 import gate_v3


def generation_request(question,hits):
    return generation_payload(question,hits)


def second_pass_requests(raw_draft,question,hits):
    draft,repairs=recover_source_quotes(raw_draft,hits)
    return {'baseline':draft,'quote_repairs':repairs,
            'ordinary':ordinary_payload(draft,hits,question),
            'verification':v2_audit_payload(draft,hits,question)}


def final_outputs(raw_draft,raw_ordinary,audit,question,hits):
    prepared=second_pass_requests(raw_draft,question,hits)
    ordinary,ordinary_repairs=recover_source_quotes(raw_ordinary,hits)
    verified=gate_v3(prepared['baseline'],audit,hits)
    return {'baseline':prepared['baseline'],'ordinary_review':ordinary,
            'span_verification':verified,'common_quote_repairs':prepared['quote_repairs'],
            'ordinary_quote_repairs':ordinary_repairs}
