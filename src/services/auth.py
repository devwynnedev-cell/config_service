from typing import Optional, List
from fastapi import HTTPException, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import jwt, JWTError

from ..models.errors import AuthenticationError, AuthorizationError

security = HTTPBearer()

class AuthService:
    """Service for handling authentication and authorization"""

    def __init__(self, secret_key: str = "your-secret-key"):  # In production, use secure key from environment
        self.secret_key = secret_key
        self.algorithm = "HS256"

    async def verify_token(
        self,
        credentials: HTTPAuthorizationCredentials = Security(security),
        required_scopes: Optional[List[str]] = None
    ) -> dict:
        """
        Verify the OAuth2 Bearer token and check required scopes
        
        Args:
            credentials: The HTTP Authorization credentials
            required_scopes: List of required scopes for the operation
            
        Returns:
            dict: The decoded token payload
            
        Raises:
            AuthenticationError: If token is invalid
            AuthorizationError: If required scopes are not present
        """
        try:
            token = credentials.credentials
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            
            if required_scopes:
                token_scopes = payload.get("scope", "").split()
                if not any(scope in token_scopes for scope in required_scopes):
                    raise AuthorizationError(
                        detail=f"Required scope(s) not found: {', '.join(required_scopes)}",
                        instance="/auth"
                    )
            
            return payload
            
        except JWTError:
            raise AuthenticationError(
                detail="Invalid authentication token",
                instance="/auth"
            )
        except Exception as e:
            raise AuthenticationError(
                detail=str(e),
                instance="/auth"
            )

    def verify_read_access(self, credentials: HTTPAuthorizationCredentials = Security(security)) -> dict:
        """Verify token has read access"""
        return self.verify_token(credentials, required_scopes=["config:read"])

    def verify_write_access(self, credentials: HTTPAuthorizationCredentials = Security(security)) -> dict:
        """Verify token has write access"""
        return self.verify_token(credentials, required_scopes=["config:write"])

    def create_test_token(self, scopes: List[str]) -> str:
        """
        Create a test token with specified scopes
        WARNING: Only for testing purposes
        """
        payload = {
            "sub": "test-user",
            "scope": " ".join(scopes)
        }
        return jwt.encode(payload, self.secret_key, algorithm=self.algorithm)
