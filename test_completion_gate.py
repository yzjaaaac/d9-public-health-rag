import copy
import unittest

from rag.gate_v3 import gate_v3
from rag.gate_v4 import PARTIAL_NOTICE, gate_v4


class CompletionGateTests(unittest.TestCase):
    def setUp(self):
        self.question = 'When does the main library open on Saturday?'
        self.hits = [{'chunk_id': 'notice', 'text': 'The main library opens at 10 on Saturday.'}]
        core = self.hits[0]['text']
        self.draft = {'answer': core + ' Parking is free.', 'abstained': False, 'claims': [
            {'text': core, 'citations': [{'chunk_id': 'notice', 'quote': core}]},
            {'text': 'Parking is free.', 'citations': [{'chunk_id': 'notice', 'quote': 'Parking is free.'}]},
        ]}
        self.audit = {'answer_status': 'partial_answer', 'verdicts': [
            {'claim_index': 0, 'verdict': 'supported'},
            {'claim_index': 1, 'verdict': 'unsupported'},
        ]}

    def run_gate(self, judge=None):
        return gate_v4(self.draft, self.audit, self.hits, self.question, judge)

    def test_releases_only_the_verified_candidate(self):
        snapshot = copy.deepcopy(self.draft)

        def judge(request):
            self.assertEqual(request['question'], self.question)
            self.assertEqual(request['candidate'], snapshot['claims'][0]['text'])
            self.assertEqual(request['retained_claims'], snapshot['claims'][:1])
            request['retained_claims'].clear()
            return {'support': 'supported', 'coverage': 'complete', 'reason': 'Answers the question.'}

        result = self.run_gate(judge)
        self.assertFalse(result['abstained'])
        self.assertEqual(result['answer'], snapshot['claims'][0]['text'])
        self.assertEqual(result['claims'], snapshot['claims'][:1])
        self.assertEqual(result['removed_claim_indices'], [1])
        self.assertEqual(self.draft, snapshot)

    def test_marks_a_safe_partial_answer(self):
        self.question = 'When does the main library open on Saturday and Sunday?'
        result = self.run_gate(lambda _: {
            'support': 'supported', 'coverage': 'partial', 'reason': 'Only Saturday is covered.'})
        self.assertFalse(result['abstained'])
        self.assertTrue(result['partial_answer'])
        self.assertTrue(result['answer'].endswith(PARTIAL_NOTICE))

    def test_refuses_unsupported_background_or_uncertain_text(self):
        for support, coverage in [('unsupported', 'complete'), ('uncertain', 'complete'),
                                  ('supported', 'no_answer'), ('supported', 'uncertain')]:
            with self.subTest(support=support, coverage=coverage):
                result = self.run_gate(lambda _: {
                    'support': support, 'coverage': coverage, 'reason': 'Do not publish.'})
                self.assertTrue(result['abstained'])
                self.assertEqual(result['claims'], [])

    def test_rejects_missing_invalid_or_failed_assessments(self):
        self.assertEqual(self.run_gate()['gate_reason'], 'completion_recheck_unavailable')
        self.assertEqual(self.run_gate(lambda _: {'coverage': 'complete'})['gate_reason'],
                         'completion_recheck_invalid')

        def unavailable(_):
            raise TimeoutError('Judge unavailable')

        self.assertEqual(self.run_gate(unavailable)['gate_reason'], 'completion_recheck_failed')

    def test_drops_a_claim_with_a_nonmatching_quote_even_if_supported(self):
        self.audit['verdicts'][1]['verdict'] = 'supported'
        result = self.run_gate(lambda _: {
            'support': 'supported', 'coverage': 'complete', 'reason': 'The core answer stands.'})
        self.assertEqual(result['claims'], self.draft['claims'][:1])

    def test_does_not_recheck_original_refusal_or_no_valid_claims(self):
        def unexpected(_):
            self.fail('The completion review was not needed.')

        self.draft['abstained'] = True
        self.assertEqual(self.run_gate(unexpected), gate_v3(self.draft, self.audit, self.hits))
        self.draft['abstained'] = False
        self.audit['verdicts'][0]['verdict'] = 'uncertain'
        self.assertEqual(self.run_gate(unexpected), gate_v3(self.draft, self.audit, self.hits))

    def test_reuses_original_output_when_every_claim_passes(self):
        self.draft['claims'].pop()
        self.audit['verdicts'].pop()
        self.audit['answer_status'] = 'supported_answer'
        self.assertEqual(self.run_gate(lambda _: self.fail('No review needed.')),
                         gate_v3(self.draft, self.audit, self.hits))


if __name__ == '__main__':
    unittest.main()
