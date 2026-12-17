"""Comprehensive backend tests for MathGenius AI."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

# Ensure backend directory is importable
BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.main import app  # noqa: E402
from app.services.math_engine import calculate_expression, solve_math  # noqa: E402
from app.services.reasoning_engine import (  # noqa: E402
    analyze_number_sequence,
    analyze_truth_table,
    try_solve_ordering_puzzle,
)

client = TestClient(app)


def test_health_endpoint():
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["app_name"] == "Reasoning Chatbot"
    assert data["math_engine"] == "SymPy"
    assert "gemini_api_key" not in data


def test_basic_arithmetic_and_percentages_and_fractions():
    r1 = calculate_expression("12 + 8 * 3")
    assert r1.exact_result == "36"
    assert r1.verification.verified is True

    r2 = solve_math("25% of 800", operation="evaluate")
    assert r2.numeric_approximation == "200"

    r3 = calculate_expression("1/2 + 1/3")
    assert r3.exact_result == "5/6"


def test_linear_and_quadratic_equations_with_verification():
    lin = solve_math("2x + 5 = 15", operation="solve")
    assert "5" in lin.answer
    assert lin.verification.verified is True
    assert lin.verification.status == "Symbolically verified"

    quad = solve_math("x^2 - 5x + 6 = 0", operation="solve")
    assert "2" in quad.answer and "3" in quad.answer
    assert quad.verification.verified is True


def test_simplification_expansion_factorization():
    simp = solve_math("(x^2 - 1)/(x - 1)", operation="simplify")
    assert simp.answer == "x + 1"
    assert simp.verification.verified is True

    exp = solve_math("(x + 2)^2", operation="expand")
    assert "x**2 + 4*x + 4" == exp.answer

    fac = solve_math("x^2 - 9", operation="factor")
    assert "(x - 3)*(x + 3)" == fac.answer


def test_calculus_diff_integrate_limit():
    deriv = solve_math("x^3 + 2*x", operation="differentiate")
    assert "3*x**2 + 2" == deriv.answer
    assert deriv.verification.verified is True
    assert deriv.verification.status == "Numerical verification"

    indef = solve_math("3*x^2", operation="integrate")
    assert "x**3 + C" == indef.answer
    assert indef.verification.verified is True
    assert indef.verification.status == "Symbolically verified"

    def_int = solve_math("x^2", operation="integrate", lower_limit="0", upper_limit="3")
    assert def_int.answer == "9"
    assert def_int.verification.verified is True

    lim = solve_math("sin(x)/x", operation="limit", point="0")
    assert lim.answer == "1"
    assert lim.verification.verified is True


def test_matrices():
    det_res = solve_math("[[1, 2], [3, 4]]", operation="matrix_det")
    assert det_res.answer == "-2"
    assert det_res.verification.verified is True

    inv_res = solve_math("[[1, 2], [3, 4]]", operation="matrix_inv")
    assert inv_res.verification.verified is True
    assert inv_res.verification.status == "Verified computationally"


def test_statistics():
    stats = solve_math("10, 20, 30, 40", operation="stats")
    assert "Mean = 25" in stats.answer
    assert stats.verification.verified is True


def test_security_and_error_handling():
    # Code injection must be rejected safely
    bad1 = client.post("/api/calculate", json={"expression": "__import__('os').system('ls')"})
    assert bad1.status_code == 400

    bad2 = client.post("/api/solve", json={"expression": "eval('1+1')", "operation": "evaluate"})
    assert bad2.status_code == 400

    # Division by zero
    div0 = client.post("/api/calculate", json={"expression": "5 / 0"})
    assert div0.status_code == 400
    assert "zero" in div0.json()["detail"].lower()

    # Excessive complexity
    huge = client.post("/api/calculate", json={"expression": "9^9999"})
    assert huge.status_code == 400

    # Invalid equation
    inv_eq = client.post("/api/solve", json={"expression": "2x + = 5", "operation": "solve"})
    assert inv_eq.status_code == 400


def test_graph_endpoint():
    res = client.post("/api/graph", json={"expressions": ["y = x^2", "1/x", "invalid(("], "x_min": -5, "x_max": 5, "num_points": 100})
    assert res.status_code == 200
    traces = res.json()["traces"]
    assert len(traces) == 3
    assert traces[0]["valid"] is True
    assert traces[1]["valid"] is True
    assert traces[2]["valid"] is False


def test_verify_endpoint():
    ok = client.post("/api/verify", json={"problem": "2*x + 5 = 15", "proposed_answer": "x = 5", "operation": "equation"})
    assert ok.status_code == 200
    assert ok.json()["verified"] is True

    wrong = client.post("/api/verify", json={"problem": "2*x + 5 = 15", "proposed_answer": "x = 7", "operation": "equation"})
    assert wrong.status_code == 200
    assert wrong.json()["verified"] is False


def test_reasoning_truth_table_and_entailment():
    tt = analyze_truth_table("P -> Q", compare_expression="~Q -> ~P")
    assert tt.classification == "Contingency"
    assert tt.equivalent_to_comparison is True
    assert tt.contrapositive is not None
    assert tt.verification.verified is True

    # Modus ponens entailment: P, P -> Q |- Q
    ent = analyze_truth_table("Q", premises=["P", "P -> Q"], conclusion="Q")
    assert ent.entailment_valid is True

    # Invalid fallacy: P -> Q, Q |- P
    inv = analyze_truth_table("P", premises=["P -> Q", "Q"], conclusion="P")
    assert inv.entailment_valid is False


def test_reasoning_sequence_and_ordering():
    seq = analyze_number_sequence("2, 6, 12, 20, 30")
    assert len(seq.candidates) >= 1
    assert seq.candidates[0].next_terms[0] == "42"
    assert seq.verification.verified is True

    order = try_solve_ordering_puzzle("A is taller than B. B is taller than C. Who is the tallest?")
    assert order is not None
    assert order["consistent"] is True
    assert order["all_satisfied"] is True
    assert "A" in order["answer"]

    cycle = try_solve_ordering_puzzle("A is taller than B. B is taller than C. C is taller than A.")
    assert cycle is not None
    assert cycle["consistent"] is False


def test_chat_and_practice_routes_without_api_key(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "")
    # Ensure deterministic math works through /api/chat even without GEMINI_API_KEY
    res = client.post("/api/chat", json={"message": "Solve 2x + 5 = 15", "learning_mode": "learning", "domain_mode": "mixed"})
    assert res.status_code == 200
    data = res.json()
    assert "5" in data["answer"]
    assert data["verification"]["verified"] is True
    assert data["ai_used"] is False
    assert data["ai_notice"]

    # Conceptual query without API key is answered cleanly from the Knowledge Base
    conc = client.post("/api/chat", json={"message": "Explain derivatives in simple language", "learning_mode": "learning", "domain_mode": "mathematics"})
    assert conc.status_code == 200
    assert "derivative" in conc.json()["answer"].lower()

    prac = client.post("/api/practice", json={"topic": "Algebra", "difficulty": "beginner", "question_type": "multiple_choice"})
    assert prac.status_code == 200
    pdata = prac.json()
    assert pdata["question"]
    assert pdata["correct_answer"]

    chk = client.post(
        "/api/practice/check",
        json={
            "question": pdata["question"],
            "correct_answer": "x = 5",
            "user_answer": "5",
            "topic": "Algebra",
            "question_type": "short_answer",
        },
    )
    assert chk.status_code == 200
    assert chk.json()["is_correct"] is True


def test_reasoning_endpoints(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "")
    tt = client.post("/api/reasoning/truth-table", json={"expression": "(P & Q) -> P"})
    assert tt.status_code == 200
    assert tt.json()["classification"] == "Tautology"

    seq = client.post("/api/reasoning/sequence", json={"terms": "3, 6, 12, 24"})
    assert seq.status_code == 200
    assert seq.json()["candidates"][0]["next_terms"][0] == "48"

    rsolve = client.post(
        "/api/reasoning/solve",
        json={"question": "A is taller than B. B is taller than C. Who is the tallest?", "category": "Analytical Reasoning"},
    )
    assert rsolve.status_code == 200
    assert "A" in rsolve.json()["answer"]
    assert rsolve.json()["verification"]["verified"] is True


def test_auth_and_basic_conversation(monkeypatch, tmp_path):
    monkeypatch.setenv("GEMINI_API_KEY", "")
    # Use isolated temporary SQLite DB for auth tests
    from app import config as cfg_mod
    test_db = tmp_path / "test_auth.db"
    orig_get_settings = cfg_mod.get_settings

    class _TestSettings(cfg_mod.Settings):
        pass

    def _mock_settings():
        s = orig_get_settings()
        return cfg_mod.Settings(
            ai_provider=s.ai_provider,
            gemini_api_key="",
            gemini_model=s.gemini_model,
            auth_secret_key="test-secret-key",
            auth_db_path=test_db,
        )

    monkeypatch.setattr("app.services.auth_service.get_settings", _mock_settings)

    reg = client.post(
        "/api/auth/register",
        json={"name": "Hruthik", "email": "hruthik@example.com", "password": "password123"},
    )
    assert reg.status_code == 200
    reg_data = reg.json()
    assert reg_data["user"]["email"] == "hruthik@example.com"
    token = reg_data["access_token"]

    # Duplicate email rejected
    dup = client.post(
        "/api/auth/register",
        json={"name": "Hruthik", "email": "hruthik@example.com", "password": "password123"},
    )
    assert dup.status_code == 409

    # Login succeeds
    login = client.post(
        "/api/auth/login",
        json={"email": "hruthik@example.com", "password": "password123"},
    )
    assert login.status_code == 200

    # Wrong password rejected
    bad_login = client.post(
        "/api/auth/login",
        json={"email": "hruthik@example.com", "password": "wrongpassword"},
    )
    assert bad_login.status_code == 401

    # /api/auth/me returns user
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["name"] == "Hruthik"

    # Basic conversation works naturally even without GEMINI_API_KEY
    hi = client.post(
        "/api/chat",
        json={"message": "Hi there!", "learning_mode": "learning", "domain_mode": "mixed"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert hi.status_code == 200
    assert "Hruthik" in hi.json()["answer"]

    how = client.post("/api/chat", json={"message": "How are you?"})
    assert how.status_code == 200
    assert how.json()["category"] == "Conversation"

    thanks = client.post("/api/chat", json={"message": "Thank you!"})
    assert thanks.status_code == 200
    assert "welcome" in thanks.json()["answer"].lower()


def test_kb_if_then_rules_and_session_memory(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "")

    # 1. IF-THEN multi-hop forward chaining
    r1 = client.post(
        "/api/chat",
        json={"message": "IF the alarm rings THEN I wake up. IF I wake up THEN I go to work. The alarm rings."},
    )
    assert r1.status_code == 200
    d1 = r1.json()
    assert "go to work" in d1["answer"].lower()
    assert len(d1["steps"]) >= 2
    assert d1["verification"]["verified"] is True

    # 2. Session memory: remember rule & fact from previous turn
    r2 = client.post(
        "/api/chat",
        json={
            "message": "IF the door is locked THEN the house is safe. What happens?",
            "history": [
                {"role": "user", "content": "The door is locked."},
                {"role": "assistant", "content": "Noted."},
            ],
        },
    )
    assert r2.status_code == 200
    assert "house is safe" in r2.json()["answer"].lower()

    # 3. Knowledge base lookup
    kb = client.post("/api/chat", json={"message": "What is Forward Chaining?"})
    assert kb.status_code == 200
    assert "forward chaining" in kb.json()["answer"].lower()
    assert kb.json()["category"] == "Knowledge Base"

    # 4. Syllogism
    syl = client.post("/api/chat", json={"message": "All humans are mortal. Socrates is a human."})
    assert syl.status_code == 200
    assert "socrates is mortal" in syl.json()["answer"].lower()

    # 5. Unrelated math turn after IF-THEN turn must compute 6+7 = 13, not repeat Turn 1
    follow = client.post(
        "/api/chat",
        json={
            "message": "6+7",
            "history": [
                {"role": "user", "content": "IF it rains THEN the ground gets wet. It rains."},
                {"role": "assistant", "content": "The ground gets wet; The road is slippery"},
            ],
        },
    )
    assert follow.status_code == 200
    assert "13" in follow.json()["answer"]
    assert "wet" not in follow.json()["answer"].lower()


def test_all_welcome_starter_prompts_zero_errors(monkeypatch):
    # Simulate an unavailable/misconfigured Gemini model to ensure every starter card still works cleanly
    from app.services.ai_service import AIServiceError

    def _fail_ai(*args, **kwargs):
        raise AIServiceError("The configured AI model is unavailable.", status_code=502)

    monkeypatch.setattr("app.routes.chat.generate_chat_completion", _fail_ai)

    starters = [
        "IF it rains THEN the ground gets wet. It rains. What happens?",
        "All humans are mortal. Socrates is a human.",
        "What is Forward Chaining?",
        "A is taller than B. B is taller than C. Who is the tallest?",
        "Solve 2x + 5 = 15",
        "Hi! What can you help me with?",
    ]
    for prompt in starters:
        r = client.post("/api/chat", json={"message": prompt})
        assert r.status_code == 200, f"Starter failed: {prompt}"
        body = r.json()
        assert body["answer"]
        assert body["explanation"]
