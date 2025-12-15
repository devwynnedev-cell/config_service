import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from src.services.auth import AuthService
from src.models.errors import AuthenticationError, AuthorizationError

@pytest.fixture
def auth_service():
    """Create an auth service with test secret key"""
    return AuthService(secret_key="test-secret-key")

@pytest.fixture
def test_token(auth_service):
    """Create a test token with read and write scopes"""
    return auth_service.create_test_token(["config:read", "config:write"])

@pytest.fixture
def read_only_token(auth_service):
    """Create a test token with read scope only"""
    return auth_service.create_test_token(["config:read"])

@pytest.fixture
def write_only_token(auth_service):
    """Create a test token with write scope only"""
    return auth_service.create_test_token(["config:write"])

@pytest.fixture
def invalid_token():
    """Create an invalid token"""
    return "invalid.token.here"

def create_credentials(token: str) -> HTTPAuthorizationCredentials:
    """Create HTTP Authorization credentials"""
    return HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)

async def test_verify_valid_token(auth_service, test_token):
    """Test verifying a valid token"""
    credentials = create_credentials(test_token)
    payload = await auth_service.verify_token(credentials)
    assert "sub" in payload
    assert "scope" in payload
    assert "config:read" in payload["scope"]
    assert "config:write" in payload["scope"]

async def test_verify_invalid_token(auth_service, invalid_token):
    """Test verifying an invalid token"""
    credentials = create_credentials(invalid_token)
    with pytest.raises(AuthenticationError) as exc:
        await auth_service.verify_token(credentials)
    assert exc.value.status == 401
    assert "Invalid authentication token" in exc.value.detail

async def test_verify_read_access_with_read_scope(auth_service, read_only_token):
    """Test verifying read access with read scope"""
    credentials = create_credentials(read_only_token)
    payload = await auth_service.verify_read_access(credentials)
    assert "config:read" in payload["scope"]

async def test_verify_read_access_without_read_scope(auth_service, write_only_token):
    """Test verifying read access without read scope"""
    credentials = create_credentials(write_only_token)
    with pytest.raises(AuthorizationError) as exc:
        await auth_service.verify_read_access(credentials)
    assert exc.value.status == 403
    assert "Required scope(s) not found: config:read" in exc.value.detail

async def test_verify_write_access_with_write_scope(auth_service, write_only_token):
    """Test verifying write access with write scope"""
    credentials = create_credentials(write_only_token)
    payload = await auth_service.verify_write_access(credentials)
    assert "config:write" in payload["scope"]

async def test_verify_write_access_without_write_scope(auth_service, read_only_token):
    """Test verifying write access without write scope"""
    credentials = create_credentials(read_only_token)
    with pytest.raises(AuthorizationError) as exc:
        await auth_service.verify_write_access(credentials)
    assert exc.value.status == 403
    assert "Required scope(s) not found: config:write" in exc.value.detail

async def test_verify_token_with_multiple_scopes(auth_service, test_token):
    """Test verifying token with multiple required scopes"""
    credentials = create_credentials(test_token)
    payload = await auth_service.verify_token(
        credentials,
        required_scopes=["config:read", "config:write"]
    )
    assert "config:read" in payload["scope"]
    assert "config:write" in payload["scope"]

async def test_verify_token_without_required_scopes(auth_service, read_only_token):
    """Test verifying token without all required scopes"""
    credentials = create_credentials(read_only_token)
    with pytest.raises(AuthorizationError) as exc:
        await auth_service.verify_token(
            credentials,
            required_scopes=["config:read", "config:write"]
        )
    assert exc.value.status == 403
    assert "Required scope(s) not found" in exc.value.detail

async def test_verify_token_with_no_scopes_required(auth_service, test_token):
    """Test verifying token when no scopes are required"""
    credentials = create_credentials(test_token)
    payload = await auth_service.verify_token(credentials, required_scopes=None)
    assert "scope" in payload
