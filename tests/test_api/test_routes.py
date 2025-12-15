import pytest
from fastapi.testclient import TestClient
import json

from src.main import app
from src.services.auth import AuthService

@pytest.fixture
def client():
    """Create a test client"""
    return TestClient(app)

@pytest.fixture
def auth_service():
    """Create an auth service for test tokens"""
    return AuthService(secret_key="test-secret-key")

@pytest.fixture
def test_token(auth_service):
    """Create a test token with all scopes"""
    return auth_service.create_test_token(["config:read", "config:write"])

@pytest.fixture
def read_token(auth_service):
    """Create a test token with read scope only"""
    return auth_service.create_test_token(["config:read"])

@pytest.fixture
def write_token(auth_service):
    """Create a test token with write scope only"""
    return auth_service.create_test_token(["config:write"])

@pytest.fixture
def auth_headers(test_token):
    """Create authorization headers"""
    return {"Authorization": f"Bearer {test_token}"}

@pytest.fixture
def test_config():
    """Create test configuration data"""
    return {
        "applicationId": "test-app",
        "applicationName": "Test Application",
        "configurationName": "test-config",
        "configurationDetails": '{"key": "value"}',
        "description": "Test configuration"
    }

def test_health_check(client):
    """Test health check endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

def test_create_config(client, auth_headers, test_config):
    """Test creating a new configuration"""
    response = client.post(
        "/config-service/config",
        json=test_config,
        headers=auth_headers
    )
    assert response.status_code == 201
    data = response.json()
    assert data["applicationId"] == test_config["applicationId"]
    assert data["configurationName"] == test_config["configurationName"]

def test_create_config_unauthorized(client, test_config):
    """Test creating config without token"""
    response = client.post("/config-service/config", json=test_config)
    assert response.status_code == 401

def test_create_config_wrong_scope(client, read_token, test_config):
    """Test creating config with read-only token"""
    headers = {"Authorization": f"Bearer {read_token}"}
    response = client.post(
        "/config-service/config",
        json=test_config,
        headers=headers
    )
    assert response.status_code == 403

def test_get_config(client, auth_headers, test_config):
    """Test retrieving a configuration"""
    # Create config first
    client.post(
        "/config-service/config",
        json=test_config,
        headers=auth_headers
    )
    
    # Get config
    response = client.get(
        f"/config-service/config/{test_config['applicationId']}/{test_config['configurationName']}",
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["applicationId"] == test_config["applicationId"]
    assert data["configurationName"] == test_config["configurationName"]

def test_get_nonexistent_config(client, auth_headers):
    """Test retrieving non-existent configuration"""
    response = client.get(
        "/config-service/config/nonexistent-app/nonexistent-config",
        headers=auth_headers
    )
    assert response.status_code == 404

def test_update_config(client, auth_headers, test_config):
    """Test updating a configuration"""
    # Create config first
    client.post(
        "/config-service/config",
        json=test_config,
        headers=auth_headers
    )
    
    # Update config
    updated_config = test_config.copy()
    updated_config["configurationDetails"] = '{"key": "new-value"}'
    response = client.put(
        f"/config-service/config/{test_config['applicationId']}/{test_config['configurationName']}",
        json=updated_config,
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["configurationDetails"] == updated_config["configurationDetails"]

def test_delete_config(client, auth_headers, test_config):
    """Test deleting a configuration"""
    # Create config first
    client.post(
        "/config-service/config",
        json=test_config,
        headers=auth_headers
    )
    
    # Delete config
    response = client.delete(
        f"/config-service/config/{test_config['applicationId']}/{test_config['configurationName']}",
        headers=auth_headers
    )
    assert response.status_code == 204
    
    # Verify deletion
    response = client.get(
        f"/config-service/config/{test_config['applicationId']}/{test_config['configurationName']}",
        headers=auth_headers
    )
    assert response.status_code == 404

def test_get_all_configs(client, auth_headers, test_config):
    """Test retrieving all configurations"""
    # Create first config
    client.post(
        "/config-service/config",
        json=test_config,
        headers=auth_headers
    )
    
    # Create second config
    second_config = test_config.copy()
    second_config["configurationName"] = "second-config"
    client.post(
        "/config-service/config",
        json=second_config,
        headers=auth_headers
    )
    
    # Get all configs
    response = client.get("/config-service/config", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert len(data["configurations"]) == 2

def test_rate_limiting(client, auth_headers):
    """Test rate limiting"""
    # Make 61 requests (1 over limit)
    for _ in range(61):
        response = client.get("/config-service/config", headers=auth_headers)
        if response.status_code == 429:
            assert "Retry-After" in response.headers
            assert "Rate limit exceeded" in response.json()["detail"]
            break
    else:
        pytest.fail("Rate limiting did not trigger")

def test_error_response_format(client, auth_headers):
    """Test error response format follows RFC7807"""
    response = client.get(
        "/config-service/config/nonexistent-app/nonexistent-config",
        headers=auth_headers
    )
    assert response.status_code == 404
    error = response.json()
    assert "type" in error
    assert "title" in error
    assert "status" in error
    assert "detail" in error
    assert "instance" in error
