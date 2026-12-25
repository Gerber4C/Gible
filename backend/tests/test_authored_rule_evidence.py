"""Public evidence taken from the authored hand rules of common 1NT auctions."""
import unittest
from pathlib import Path

from engine.auction import Auction
from engine.cards import Hand
from engine.deal_sampler import sample_deals
from engine.hand_quality import assess_quality
from engine.loader import load_profile
from engine.public_evidence import derive_public_evidence
from engine.selector import choose_bid
from engine.simulator import simulate_auction


ROOT = Path(__file__).resolve().parents[1]
OPENER = 'SAQ75HA8DA864CJT6'


class AuthoredRuleEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile = load_profile('daqiush_2over1', ROOT)

    def evidence(self, calls):
        return derive_public_evidence(self.profile, Auction.parse(calls, dealer='n'))

    def accepts(self, evidence, seat, hand):
        hand = Hand.parse(hand)
        return all(item.accepts(hand) for item in evidence.promises if item.seat == seat)

    def test_transfers_promise_five_cards_in_both_majors(self):
        for calls, major in (('1NP2DP2H', 'H'), ('1NP2HP2S', 'S')):
            with self.subTest(major=major):
                evidence = self.evidence(calls)
                self.assertEqual(evidence.constraints['s']['min_lengths'][major], 5)

    def test_signoff_pass_limits_responder(self):
        evidence = self.evidence('1NPP')
        self.assertTrue(self.accepts(evidence, 's', 'SJ75H964DQ864CJT6'))
        self.assertFalse(self.accepts(evidence, 's', 'SKJ7HK96DA864CJT6'))

    def test_three_notrump_excludes_a_hand_too_weak_for_game(self):
        evidence = self.evidence('1NP3NP')
        self.assertFalse(self.accepts(evidence, 's', 'SJ75H964DQ864CJT6'))

    def test_stayman_denial_limits_both_majors(self):
        evidence = self.evidence('1NP2CP2DP')
        self.assertEqual(evidence.constraints['n']['max_lengths'], {'H': 3, 'S': 3})

    def test_five_card_major_inquiry_replies(self):
        for reply, major in (('3H', 'H'), ('3S', 'S')):
            with self.subTest(reply=reply):
                evidence = self.evidence('1NP3CP' + reply + 'P')
                self.assertEqual(evidence.constraints['n']['min_lengths'][major], 5)
        denial = self.evidence('1NP3CP3DP')
        self.assertEqual(denial.constraints['n']['max_lengths'], {'H': 4, 'S': 4})

    def test_answer_to_major_invitation_shows_opener_strength(self):
        for calls, bound in (('1NP2CP2HP2SP4S', ('min_hcp', 15)),
                             ('1NP2CP2HP2SP2N', ('max_hcp', 16))):
            with self.subTest(calls=calls):
                key, value = bound
                self.assertEqual(self.evidence(calls).constraints['n'][key], value)

    def test_major_invitation_answer_judges_fifteen_and_sixteen(self):
        # The owner's lines: 15 HCP needs K-R 17, 16 HCP needs K-R 16.
        openers = (('SKT83HAKQ3DK82CT7', 16.0, False),
                   ('SAKT5HKJ94DA96CT7', 16.8, False),
                   ('SAKT5HAT87D874CA9', 17.05, True),
                   ('SAQ74HKQ74DK65CQ3', 14.95, False),
                   ('SK542HKJ83DA5CKQ6', 15.35, False),
                   ('SA432HK852DK5CAQ7', 16.2, True))
        for prefix, reject, accept in (('1NP2CP2HP2SP', 'P', '4S'),
                                       ('1NP2CP2HP3HP', 'P', '4H'),
                                       ('1NP2HP2SP3SP', 'P', '4S'),
                                       ('1NP2DP2HP3HP', 'P', '4H')):
            shown = {call: self.evidence(prefix + call) for call in (reject, accept)}
            for cards, points, accepts in openers:
                with self.subTest(prefix=prefix, opener=cards):
                    hand = Hand.parse(cards)
                    self.assertAlmostEqual(assess_quality(hand)['kr_points'], points)
                    expected = accept if accepts else reject
                    self.assertEqual(choose_bid(self.profile, Auction.parse(prefix),
                                                hand).call, expected)
                    # Only the last promise: some of these openers would have
                    # superaccepted a transfer instead of reaching this point.
                    self.assertEqual({call for call, evidence in shown.items()
                                      if evidence.promises[-1].accepts(hand)}, {expected})

    def test_texas_game_placement_adds_no_upper_strength_limit(self):
        # Responder's saved plan places game with this hand, which also has
        # mild slam interest; a game-only reading would exclude it.
        responder = 'ST98HKJT743D5CAK4'
        result = simulate_auction(self.profile, {'n': OPENER, 's': responder},
                                  dealer='n', environment={'scoring': 'IMP'})
        evidence = self.evidence(''.join(result.calls))
        self.assertTrue(self.accepts(evidence, 's', responder))

    def test_samples_satisfy_every_promise(self):
        evidence = self.evidence('1NP2HP2SPP')
        result = sample_deals('n', OPENER, public_evidence=evidence,
                              sample_count=5, seed=7, max_attempts=5000)
        self.assertTrue(all(evidence.accepts(deal) for deal in result.deals))
        self.assertTrue(all(deal['s'].length('S') >= 5 for deal in result.deals))


if __name__ == '__main__':
    unittest.main()
