from fastapi.testclient import TestClient

from app.main import app, create_app


def test_health_returns_ok_when_service_is_running() -> None:
    # Given
    client = TestClient(app)

    # When
    response = client.get("/health")

    # Then
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "umpa-food-api"
    assert isinstance(payload["version"], str)
    assert payload["version"]


def test_development_cors_allows_local_app_origin() -> None:
    # Given
    client = TestClient(app)

    # When
    response = client.options(
        "/health",
        headers={
            "Access-Control-Request-Method": "GET",
            "Origin": "http://localhost:3000",
        },
    )

    # Then
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"


def test_disallowed_cors_origin_uses_error_envelope() -> None:
    # Given
    client = TestClient(app)

    # When
    response = client.options(
        "/health",
        headers={
            "Access-Control-Request-Method": "GET",
            "Origin": "https://evil.example",
        },
    )

    # Then
    assert response.status_code == 400
    assert response.headers["content-type"] == "application/json"
    assert int(response.headers["content-length"]) == len(response.content)
    assert response.json() == {
        "error": {
            "code": "CORS_REQUEST_DENIED",
            "message": "CORS preflight request denied",
            "details": {"origin": "https://evil.example"},
        }
    }


def test_validation_error_uses_error_envelope_when_payload_is_malformed() -> None:
    # Given
    client = TestClient(app)

    # When
    response = client.post("/units/convert", json={"from_unit": 123})

    # Then
    assert response.status_code == 422
    assert response.json() == {
        "error": {
            "code": "VALIDATION_ERROR",
            "message": "Request validation failed",
            "details": [
                {
                    "field": "body.from_unit",
                    "message": "Input should be a valid string",
                    "type": "string_type",
                },
                {
                    "field": "body.to_unit",
                    "message": "Field required",
                    "type": "missing",
                },
                {
                    "field": "body.value",
                    "message": "Field required",
                    "type": "missing",
                },
            ],
        }
    }


def test_unsupported_units_use_domain_error_envelope() -> None:
    # Given
    client = TestClient(app)

    # When
    response = client.post(
        "/units/convert",
        json={"from_unit": "cup", "to_unit": "g", "value": 1},
    )

    # Then
    assert response.status_code == 422
    assert response.json() == {
        "error": {
            "code": "INVALID_UNIT_CONVERSION",
            "message": "Unsupported unit conversion",
            "details": {"from_unit": "cup", "to_unit": "g"},
        }
    }


def test_missing_route_uses_error_envelope() -> None:
    # Given
    client = TestClient(app)

    # When
    response = client.get("/missing")

    # Then
    assert response.status_code == 404
    assert response.json() == {
        "error": {
            "code": "NOT_FOUND",
            "message": "Not Found",
            "details": {"status_code": 404},
        }
    }


def test_unexpected_error_is_redacted_in_error_envelope() -> None:
    # Given
    isolated_app = create_app()

    @isolated_app.get("/failure")
    def fail() -> None:
        msg = "OPENAI_API_KEY=must-not-escape"
        raise RuntimeError(msg)

    client = TestClient(isolated_app, raise_server_exceptions=False)

    # When
    response = client.get("/failure")

    # Then
    assert response.status_code == 500
    assert response.json() == {
        "error": {
            "code": "INTERNAL_SERVER_ERROR",
            "message": "Internal server error",
            "details": {},
        }
    }
