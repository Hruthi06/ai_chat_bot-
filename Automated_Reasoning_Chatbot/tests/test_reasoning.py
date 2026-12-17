"""Unit and integration tests for Automated Reasoning Chatbot."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parent.parent
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from modules.input_processor import process_input  # noqa: E402
from modules.knowledge_base import KnowledgeBase  # noqa: E402
from modules.reasoning_engine import ReasoningEngine  # noqa: E402
from modules.response_generator import generate_response  # noqa: E402


class TestAutomatedReasoningChatbot(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp_dir.name) / "test_chatbot.db"
        self.kb = KnowledgeBase(db_path=self.db_path)
        self.engine = ReasoningEngine(self.kb)

    def tearDown(self) -> None:
        self.tmp_dir.cleanup()

    def _ask(self, text: str):
        processed = process_input(text)
        outcome = self.engine.reason(processed)
        reply = generate_response(outcome)
        self.engine.session_memory.append((text, reply.answer))
        self.kb.save_chat_turn(text, reply.answer)
        return outcome, reply

    def test_concept_definitions(self) -> None:
        _, r_py = self._ask("What is Python?")
        self.assertIn("programming language", r_py.answer.lower())

        _, r_ai = self._ask("What is AI?")
        self.assertIn("artificial intelligence", r_ai.answer.lower())

        _, r_ml = self._ask("What is machine learning?")
        self.assertIn("learn patterns from data", r_ml.answer.lower())

        _, r_fc = self._ask("What is forward chaining?")
        self.assertIn("known facts", r_fc.answer.lower())

    def test_driving_licence_forward_chaining(self) -> None:
        outcome, reply = self._ask("Is a person eligible for a driving licence?")
        self.assertTrue(outcome.found)
        self.assertEqual(outcome.answer_type, "inference")
        self.assertGreaterEqual(len(outcome.fired_rules), 2)
        self.assertIn("meets basic licence conditions", reply.answer.lower())
        self.assertIn("Driving Licence Age Check", reply.explanation)
        self.assertIn("Driving Licence Basic Conditions", reply.explanation)

    def test_python_to_django_rule(self) -> None:
        outcome, reply = self._ask("Can Python knowledge help with Django?")
        self.assertTrue(outcome.found)
        self.assertIn("can learn django", reply.answer.lower())

    def test_unknown_question_handling(self) -> None:
        outcome, reply = self._ask("What is the capital of an unknown planet?")
        self.assertFalse(outcome.found)
        self.assertEqual(outcome.answer_type, "unknown")
        self.assertIn("don't know", reply.answer.lower())

    def test_teaching_custom_fact_and_rule(self) -> None:
        self._ask("Fact: has_degree")
        outcome, reply = self._ask("IF has_degree THEN eligible_for_interview")
        self.assertTrue(outcome.found)
        self.assertIn("eligible for interview", reply.answer.lower())

    def test_session_memory_and_sqlite_history(self) -> None:
        self._ask("What is Python?")
        _, recall = self._ask("What did I ask earlier?")
        self.assertIn("What is Python?", recall.answer)

        history = self.kb.get_chat_history()
        self.assertEqual(len(history), 2)

        self.kb.clear_chat_history()
        self.assertEqual(len(self.kb.get_chat_history()), 0)

    def test_backward_chaining_and_cycle_guard(self) -> None:
        proven, steps = self.engine.backward_chain("meets_basic_licence_conditions")
        self.assertTrue(proven)
        self.assertGreaterEqual(len(steps), 2)
        self.assertEqual(steps[-1].derived_fact, "meets_basic_licence_conditions")

        # Circular rules must not infinite-loop
        self.kb.add_rule("Cycle A", ["loop_b"], "loop_a", "loop")
        self.kb.add_rule("Cycle B", ["loop_a"], "loop_b", "loop")
        proven_cycle, _ = self.engine.backward_chain("loop_a")
        self.assertFalse(proven_cycle)

    def test_contradiction_detection(self) -> None:
        self._ask("Fact: rain")
        outcome, reply = self._ask("Fact: not_rain")
        self.assertTrue(outcome.contradictions)
        self.assertIn("contradiction detected", reply.answer.lower())


if __name__ == "__main__":
    unittest.main()
