# Automated REST API Validation Framework

> Python · FastAPI · PostgreSQL · GitHub Actions

A data-driven framework that validates 40+ REST endpoints using parameterized schema assertions, boundary testing, and failure injection — integrated into a GitHub Actions CI pipeline with 100% data consistency checks against PostgreSQL.

---

## Structure

```
api_validator/
├── tests/
│   ├── test_api.py          # Main parametrized test suite
│   └── data/                # JSON test-case data files
│       ├── users.json
│       ├── products.json
│       ├── create_user.json
│       └── orders.json
├── schemas/                 # JSON Schema definitions for response validation
│   ├── user.json
│   ├── product.json
│   └── order_list.json
├── utils/
│   ├── db_validator.py      # PostgreSQL cross-verification
│   ├── schema_validator.py  # JSON Schema validation helper
│   └── report_generator.py  # HTML report builder
├── reports/                 # Generated test reports (git-ignored)
├── .github/workflows/
│   └── api_tests.yml        # GitHub Actions CI pipeline
└── requirements.txt
```

## Setup

```bash
pip install -r requirements.txt
```

Set environment variables:

```bash
export API_BASE_URL=http://localhost:8000
export DATABASE_URL=postgresql://user:pass@localhost:5432/yourdb
```

## Run Tests

```bash
# All tests with HTML report
pytest tests/ -v --html=reports/test_report.html --self-contained-html

# Specific class only
pytest tests/test_api.py::TestBoundary -v

# Failure injection only
pytest tests/test_api.py::TestFailureInjection -v
```

## Key Features

| Feature | Description |
|---|---|
| **Parametrized tests** | JSON-driven test cases — add cases without touching test code |
| **Schema validation** | jsonschema Draft-7 validates every response field and type |
| **DB cross-verification** | Every API response cross-checked against PostgreSQL source-of-truth |
| **Boundary testing** | Zero, negative, max-int, oversized payloads, special characters |
| **Failure injection** | Missing auth, invalid tokens, wrong content-type, duplicates, malformed JSON |
| **CI pipeline** | Fully automated via GitHub Actions on every push/PR |
| **HTML report** | Auto-generated pass/fail report uploaded as CI artifact |
