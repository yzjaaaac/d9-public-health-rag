import copy
import unittest

from rag.review_v2 import ReviewValidationError, apply_review, review_with_evidence
from review_evidence_demo import demo


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.quote = 'On Saturdays, the main library opens at 10 for card holders.'
        self.hits = [{'chunk_id': 'notice', 'text': 'Hours. ' + self.quote}]
        self.old = 'On Saturdays the main library opens at 9 for all visitors.'
        self.new = 'On Saturdays the main library opens at 10 for card holders.'
        self.draft = {'answer': self.old, 'abstained': False, 'claims': [
            {'text': self.old, 'citations': [{'chunk_id': 'notice', 'quote': self.quote}]}
        ]}
        self.response = {'abstained': False, 'claims': [
            {'text': self.new, 'citations': [{'chunk_id': 'notice', 'quote': self.quote}]}
        ], 'changes': [{'before_indices': [0], 'after_indices': [0],
                        'reason': 'The notice gives 10 and limits access to card holders.'}]}

    def test_change_shows_original_quote_and_reason_with_one_call(self):
        requests = []

        def reviewer(request):
            requests.append(request)
            return self.response

        out = review_with_evidence(self.draft, 'When does it open?', self.hits, reviewer)
        self.assertEqual(len(requests), 1)
        self.assertEqual(requests[0]['evidence'], self.hits)
        self.assertEqual(out['answer'], self.new)
        self.assertIn(self.quote, out['answer_with_citations'])
        change = out['review_record']['changes'][0]
        self.assertEqual(change['before'][0]['text'], self.old)
        self.assertEqual(change['reason'], self.response['changes'][0]['reason'])
        span = change['after'][0]['citations'][0]
        self.assertEqual(span, out['claims'][0]['citations'][0])
        self.assertEqual(self.hits[0]['text'][span['start_char']:span['end_char']], self.quote)

    def test_blocks_unlogged_or_unexplained_change(self):
        missing = copy.deepcopy(self.response)
        missing['changes'] = []
        with self.assertRaisesRegex(ReviewValidationError, 'Missing change record'):
            apply_review(self.draft, missing, self.hits)
        self.response['changes'][0]['reason'] = ' '
        with self.assertRaisesRegex(ReviewValidationError, 'requires a reason'):
            apply_review(self.draft, self.response, self.hits)

    def test_blocks_fabricated_quote_or_unknown_source(self):
        for quote in ({'chunk_id': 'notice', 'quote': 'opens at 9'},
                      {'chunk_id': 'external', 'quote': self.quote}):
            with self.subTest(quote=quote):
                self.response['claims'][0]['citations'] = [quote]
                with self.assertRaisesRegex(ReviewValidationError, 'claim_0_citation_0_'):
                    apply_review(self.draft, self.response, self.hits)

    def test_deletion_without_source_uses_a_reason_without_inventing_a_quote(self):
        self.draft['claims'].append({'text': 'Parking is free.', 'citations': []})
        self.response['changes'].append({'before_indices': [1], 'after_indices': [],
                                         'removal_basis': 'no_support',
                                         'reason': 'The evidence does not mention parking.'})
        out = apply_review(self.draft, self.response, self.hits)
        self.assertNotIn('Parking', out['answer'])
        self.assertEqual(out['review_record']['changes'][1]['removal_citations'], [])
        self.response['changes'][1]['removal_basis'] = 'contradicted'
        with self.assertRaisesRegex(ReviewValidationError, 'Cite the source'):
            apply_review(self.draft, self.response, self.hits)

    def test_replacing_only_the_quote_is_logged(self):
        self.draft['claims'][0] = {'text': self.new, 'citations': [
            {'chunk_id': 'notice', 'quote': 'opens at 10'}]}
        self.draft['answer'] = self.new
        self.response['changes'][0]['reason'] = 'Extend the quote to cover who can enter.'
        result = apply_review(self.draft, self.response, self.hits)
        self.assertEqual(result['review_record']['changes'][0]['after'][0]['citations'][0]['quote'],
                         self.quote)

    def test_extra_unreviewed_prose_cannot_appear_in_the_final_answer(self):
        self.response['answer'] = 'The building opens to everyone at 9.'
        result = apply_review(self.draft, self.response, self.hits)
        self.assertEqual(result['answer'], self.new)

    def test_abstention_retains_the_edit_trail_and_missing_information(self):
        result = apply_review(self.draft, {
            'abstained': True, 'claims': [], 'missing_information': 'There are no Sunday hours.',
            'changes': [{'before_indices': [0], 'after_indices': [],
                         'removal_basis': 'not_needed', 'reason': 'The question asks about Sunday.'}],
        }, self.hits)
        self.assertTrue(result['abstained'])
        self.assertEqual(result['claims'], [])
        self.assertIn('Sunday', result['review_record']['missing_information'])

    def test_archived_case_handles_edits_in_draft_prose_and_claim_list(self):
        first, second = (case['review_v2'] for case in demo()['cases'])
        self.assertEqual(first['review_record']['changes'][0]['before'], [])
        self.assertIn('children should be closely supervised',
                      first['review_record']['changes'][0]['draft_excerpt'])
        self.assertEqual(second['review_record']['changes'][0]['before'][0]['claim_index'], 1)
        self.assertEqual(second['review_record']['changes'][1]['removal_basis'], 'not_needed')


if __name__ == '__main__':
    unittest.main()
