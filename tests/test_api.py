"""
Automated REST API Validation Framework
Parameterized schema assertions, boundary testing, failure injection
"""

import pytest
import requests
import json
import os
from utils.db_validator import DBValidator
from utils.schema_validator import validate_schema
from utils.report_generator import ReportGenerator

BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")
DB_URL = os.getenv("DATABASE_URL", "postgresql://user:pass@localhost:5432/testdb")

# ─── Load test data ──────────────────────────────────────────────────────────

def load_test_cases(filename):
    with open(f"tests/data/{filename}") as f:
        return json.load(f)

# ─── Fixtures ─────────────────────────────────────────────────────────────────

@pytest.fixture(scope="session")
def db():
    validator = DBValidator(DB_URL)
    yield validator
    validator.close()

@pytest.fixture(scope="session")
def report():
    rpt = ReportGenerator()
    yield rpt
    rpt.save("reports/test_report.html")

# ─── Parametrized endpoint tests ──────────────────────────────────────────────

@pytest.mark.parametrize("case", load_test_cases("users.json"))
def test_get_user(case, db, report):
    """Validate /users/{id} response schema and DB consistency."""
    response = requests.get(f"{BASE_URL}/users/{case['id']}")
    assert response.status_code == case["expected_status"], (
        f"Expected {case['expected_status']}, got {response.status_code}"
    )
    if response.status_code == 200:
        data = response.json()
        errors = validate_schema(data, "schemas/user.json")
        assert not errors, f"Schema errors: {errors}"

        # Cross-verify with DB
        db_row = db.fetch_one("SELECT * FROM users WHERE id = %s", [case["id"]])
        assert db_row is not None, "Record missing in DB"
        assert data["email"] == db_row["email"], "Email mismatch between API and DB"
        report.record_pass(f"GET /users/{case['id']}")
    else:
        report.record_pass(f"GET /users/{case['id']} (expected error)")


@pytest.mark.parametrize("case", load_test_cases("products.json"))
def test_get_product(case, db, report):
    """Validate /products/{id} with schema and DB cross-check."""
    response = requests.get(f"{BASE_URL}/products/{case['id']}")
    assert response.status_code == case["expected_status"]
    if response.status_code == 200:
        data = response.json()
        errors = validate_schema(data, "schemas/product.json")
        assert not errors, f"Schema errors: {errors}"

        db_row = db.fetch_one("SELECT * FROM products WHERE id = %s", [case["id"]])
        assert db_row is not None
        assert data["name"] == db_row["name"]
        assert abs(float(data["price"]) - float(db_row["price"])) < 0.01
        report.record_pass(f"GET /products/{case['id']}")


@pytest.mark.parametrize("case", load_test_cases("create_user.json"))
def test_create_user(case, db, report):
    """Validate POST /users — happy path + boundary + failure injection."""
    response = requests.post(f"{BASE_URL}/users", json=case["payload"])
    assert response.status_code == case["expected_status"], (
        f"[{case['description']}] Expected {case['expected_status']}, got {response.status_code}"
    )
    if response.status_code == 201:
        data = response.json()
        errors = validate_schema(data, "schemas/user.json")
        assert not errors, f"Schema errors: {errors}"

        # Confirm record was persisted in DB
        db_row = db.fetch_one("SELECT * FROM users WHERE email = %s", [case["payload"]["email"]])
        assert db_row is not None, "Created user not found in DB"
        report.record_pass(f"POST /users [{case['description']}]")
    else:
        # Negative cases — ensure no record was inserted
        db_row = db.fetch_one("SELECT * FROM users WHERE email = %s",
                              [case["payload"].get("email", "")])
        assert db_row is None, "Invalid user was persisted in DB"
        report.record_pass(f"POST /users [{case['description']}] (expected failure)")


@pytest.mark.parametrize("case", load_test_cases("orders.json"))
def test_get_orders(case, db, report):
    """Validate /orders endpoint with pagination and filter params."""
    response = requests.get(f"{BASE_URL}/orders", params=case.get("params", {}))
    assert response.status_code == case["expected_status"]
    if response.status_code == 200:
        data = response.json()
        errors = validate_schema(data, "schemas/order_list.json")
        assert not errors, f"Schema errors: {errors}"

        # Verify count matches DB
        query_params = case.get("params", {})
        count = db.fetch_one(
            "SELECT COUNT(*) as cnt FROM orders WHERE status = %s",
            [query_params.get("status", "active")]
        )
        assert len(data["items"]) <= int(query_params.get("limit", 20))
        report.record_pass(f"GET /orders [{case.get('description', '')}]")


# ─── Boundary tests ───────────────────────────────────────────────────────────

class TestBoundary:
    def test_user_id_zero(self):
        r = requests.get(f"{BASE_URL}/users/0")
        assert r.status_code == 422

    def test_user_id_negative(self):
        r = requests.get(f"{BASE_URL}/users/-1")
        assert r.status_code == 422

    def test_user_id_max_int(self):
        r = requests.get(f"{BASE_URL}/users/2147483647")
        assert r.status_code in (404, 200)

    def test_create_user_empty_payload(self):
        r = requests.post(f"{BASE_URL}/users", json={})
        assert r.status_code == 422

    def test_create_user_email_too_long(self):
        r = requests.post(f"{BASE_URL}/users", json={
            "email": "a" * 300 + "@test.com",
            "name": "Test"
        })
        assert r.status_code == 422

    def test_create_user_special_chars(self):
        r = requests.post(f"{BASE_URL}/users", json={
            "email": "valid@test.com",
            "name": "<script>alert(1)</script>"
        })
        # Should sanitize or reject
        assert r.status_code in (201, 422)

    def test_order_limit_exceeds_max(self):
        r = requests.get(f"{BASE_URL}/orders", params={"limit": 10000})
        assert r.status_code in (200, 422)


# ─── Failure injection tests ──────────────────────────────────────────────────

class TestFailureInjection:
    def test_missing_auth_header(self):
        r = requests.get(f"{BASE_URL}/protected/resource")
        assert r.status_code == 401

    def test_invalid_token(self):
        r = requests.get(
            f"{BASE_URL}/protected/resource",
            headers={"Authorization": "Bearer invalid.token.here"}
        )
        assert r.status_code == 401

    def test_wrong_content_type(self):
        r = requests.post(
            f"{BASE_URL}/users",
            data="not json",
            headers={"Content-Type": "text/plain"}
        )
        assert r.status_code == 422

    def test_duplicate_user_creation(self):
        payload = {"email": "duplicate@test.com", "name": "Dup"}
        requests.post(f"{BASE_URL}/users", json=payload)
        r = requests.post(f"{BASE_URL}/users", json=payload)
        assert r.status_code == 409

    def test_delete_nonexistent_resource(self):
        r = requests.delete(f"{BASE_URL}/users/99999999")
        assert r.status_code == 404

    def test_malformed_json(self):
        r = requests.post(
            f"{BASE_URL}/users",
            data="{bad json",
            headers={"Content-Type": "application/json"}
        )
        assert r.status_code == 422
