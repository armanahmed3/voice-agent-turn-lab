import json
import unittest
from pathlib import Path

from voice_turn_lab import analyse, main

HERE = Path(__file__).parent


def turn(speaker, start, end, text=""):
    return {"speaker": speaker, "start": start, "end": end, "text": text}


class AnalyseTests(unittest.TestCase):
    def test_clean_call_scores_high(self):
        turns = [turn("agent", 0, 3), turn("user", 3.4, 6), turn("agent", 6.6, 9),
                 turn("user", 9.3, 11), turn("agent", 11.5, 13)]
        r = analyse(turns)
        self.assertEqual(r["interruptions"], [])
        self.assertEqual(r["dead_air"], [])
        self.assertGreaterEqual(r["quality_score"], 90)
        self.assertEqual(r["response_latency"]["count"], 2)
        self.assertAlmostEqual(r["response_latency"]["median"], 0.55, places=2)

    def test_agent_interruption_detected(self):
        turns = [turn("user", 0, 10), turn("agent", 6, 9)]
        r = analyse(turns)
        self.assertEqual(r["agent_interruptions"], 1)
        self.assertEqual(r["interruptions"][0]["overlap_seconds"], 4)
        self.assertLess(r["quality_score"], 100)

    def test_user_barge_in_is_not_agent_fault(self):
        turns = [turn("agent", 0, 10), turn("user", 4, 6), turn("agent", 6.5, 8)]
        r = analyse(turns)
        self.assertEqual(r["user_interruptions"], 1)
        self.assertEqual(r["agent_interruptions"], 0)

    def test_dead_air_detected(self):
        turns = [turn("user", 0, 2), turn("agent", 5.5, 8)]
        r = analyse(turns)
        self.assertEqual(len(r["dead_air"]), 1)
        self.assertEqual(r["dead_air"][0]["seconds"], 3.5)
        self.assertEqual(r["response_latency"]["slow_responses"], 1)

    def test_latency_excludes_overlaps(self):
        turns = [turn("user", 0, 5), turn("agent", 4, 6), turn("user", 7, 9),
                 turn("agent", 9.5, 11)]
        r = analyse(turns)
        self.assertEqual(r["response_latency"]["count"], 1)
        self.assertEqual(r["response_latency"]["median"], 0.5)

    def test_agent_monologue_penalised(self):
        turns = [turn("agent", 0, 40), turn("user", 40.5, 42), turn("agent", 42.5, 60)]
        r = analyse(turns)
        self.assertGreater(r["agent_talk_share"], 0.75)
        self.assertLess(r["quality_score"], 100)

    def test_invalid_turn_rejected(self):
        with self.assertRaises(ValueError):
            analyse([turn("user", 5, 2)])


class FixtureTests(unittest.TestCase):
    def test_sample_clinic_call(self):
        data = json.loads((HERE / "fixtures" / "clinic-call.json").read_text())
        r = analyse(data["turns"])
        # Sample deliberately contains: 1 user barge-in, 1 agent cut-in,
        # 1 dead-air gap, and measurable latencies.
        self.assertEqual(r["user_interruptions"], 1)
        self.assertEqual(r["agent_interruptions"], 1)
        self.assertEqual(len(r["dead_air"]), 1)
        self.assertIsNotNone(r["response_latency"])
        self.assertGreater(r["turns"], 8)

    def test_cli_runs(self):
        self.assertEqual(main([str(HERE / "fixtures" / "clinic-call.json")]), 0)


if __name__ == "__main__":
    unittest.main()
