"""Recover original spans for UNIQUE horizontal-space-only quotation differences.

No evidence text is modified. This is provenance repair, not entailment checking.
"""
import copy
import unicodedata


def space_key(text):
    # Keep character count and offsets. Do not change newlines, punctuation or numbers.
    return ''.join(' ' if unicodedata.category(c) == 'Zs' else c for c in text)


def recover_spacing_quotes(draft, hits):
    revised = copy.deepcopy(draft)
    repairs = []
    sources = {h['chunk_id']: h['text'] for h in hits}
    if not isinstance(revised, dict) or not isinstance(revised.get('claims'), list):
        return revised, repairs
    for i, claim in enumerate(revised['claims']):
        if not isinstance(claim, dict) or not isinstance(claim.get('citations'), list):
            continue
        for j, citation in enumerate(claim['citations']):
            if not isinstance(citation, dict):
                continue
            quote, cid = citation.get('quote'), citation.get('chunk_id')
            if not isinstance(quote, str) or not quote.strip() or not isinstance(cid, str) or cid not in sources:
                continue
            text = sources[cid]
            if quote in text:
                continue
            key, needle = space_key(text), space_key(quote)
            first = key.find(needle)
            if first < 0 or key.find(needle, first + 1) >= 0:
                continue
            restored = text[first:first + len(quote)]
            assert len(restored) == len(quote) and space_key(restored) == needle
            citation['quote'] = restored
            repairs.append({'claim_index': i, 'citation_index': j, 'chunk_id': cid,
                'before': quote, 'after': restored, 'start_char': first,
                'end_char': first + len(quote), 'repair': 'unique_horizontal_space_variant_only'})
    return revised, repairs
