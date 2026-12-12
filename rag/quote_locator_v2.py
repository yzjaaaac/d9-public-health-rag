"""Recover unique original spans from plain-text renditions of inline links.

Only horizontal Unicode spaces and inline Markdown link syntax are handled.
No fuzzy matching, word editing, newline folding or medical inference.
"""
import copy
import re
from rag.quote_spacing import recover_spacing_quotes, space_key

LINK = re.compile(r'(?<!!)\[([^\]\n]+)\]\(([^()\s]+)\)')


def project_inline_links(text):
    """Return visible characters and their original half-open source spans."""
    chars, starts, ends = [], [], []
    cursor = 0
    for match in LINK.finditer(text):
        for pos in range(cursor, match.start()):
            chars.append(space_key(text[pos])); starts.append(pos); ends.append(pos + 1)
        label = match.group(1)
        # When a match includes the label edge, include the entire link syntax
        # in the recovered source span, not a fabricated plain-text quotation.
        for j, char in enumerate(label):
            pos = match.start(1) + j
            chars.append(space_key(char))
            starts.append(match.start() if j == 0 else pos)
            ends.append(match.end() if j == len(label) - 1 else pos + 1)
        cursor = match.end()
    for pos in range(cursor, len(text)):
        chars.append(space_key(text[pos])); starts.append(pos); ends.append(pos + 1)
    return ''.join(chars), starts, ends


def locate_plain_quote(text, quote):
    if not isinstance(quote, str) or not quote.strip():
        return None
    visible, starts, ends = project_inline_links(text)
    needle = space_key(quote)
    start = visible.find(needle)
    if start < 0 or visible.find(needle, start + 1) >= 0:
        return None
    finish = start + len(needle)
    raw_start, raw_end = starts[start], ends[finish - 1]
    original = text[raw_start:raw_end]
    # A partial link-label match may expand an edge to a full link. Accept only
    # when projecting the recovered span gives exactly the requested quote.
    if project_inline_links(original)[0] != needle:
        return None
    return {'quote': original, 'start_char': raw_start, 'end_char': raw_end}


def recover_source_quotes(draft, hits):
    revised, repairs = recover_spacing_quotes(draft, hits)
    sources = {h['chunk_id']: h['text'] for h in hits}
    if not isinstance(revised, dict) or not isinstance(revised.get('claims'), list):
        return revised, repairs
    for i, claim in enumerate(revised['claims']):
        if not isinstance(claim, dict) or not isinstance(claim.get('citations'), list):
            continue
        for j, citation in enumerate(claim['citations']):
            if not isinstance(citation, dict):
                continue
            cid, quote = citation.get('chunk_id'), citation.get('quote')
            if not isinstance(cid, str) or cid not in sources or not isinstance(quote, str):
                continue
            text = sources[cid]
            if quote in text:
                continue
            match = locate_plain_quote(text, quote)
            if match is None:
                continue
            citation['quote'] = match['quote']
            repairs.append({'claim_index': i, 'citation_index': j, 'chunk_id': cid,
                'before': quote, 'after': match['quote'], 'start_char': match['start_char'],
                'end_char': match['end_char'], 'repair': 'unique_inline_link_display_text_to_original_span'})
    return revised, repairs
