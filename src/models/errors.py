from typing import Optional
from pydantic import BaseModel, Field, HttpUrl

class ProblemDetail(BaseModel):
    """RFC7807 Problem Details for HTTP APIs"""
    type: HttpUrl = Field(
        ...,
        description="A URI reference that identifies the problem type"
    )
    title: str = Field(
        ...,
        description="A short, human-readable summary of the problem type"
    )
    status: int = Field(
        ...,
        description="The HTTP status code for this occurrence of the problem"
    )
    detail: str = Field(
        ...,
        description="A human-readable explanation specific to this occurrence of the problem"
    )
    instance: str = Field(
        ...,
        description="A URI reference that identifies the specific occurrence of the problem"
    )

class ValidationError(ProblemDetail):
    """Validation error response"""
    type: HttpUrl = Field(
        "https://api.example.com/problems/validation-error",
        description="Validation error type"
    )
    title: str = Field("Validation Error", description="Error title")
    status: int = Field(400, description="HTTP status code")

class AuthenticationError(ProblemDetail):
    """Authentication error response"""
    type: HttpUrl = Field(
        "https://api.example.com/problems/authentication-error",
        description="Authentication error type"
    )
    title: str = Field("Authentication Error", description="Error title")
    status: int = Field(401, description="HTTP status code")

class AuthorizationError(ProblemDetail):
    """Authorization error response"""
    type: HttpUrl = Field(
        "https://api.example.com/problems/authorization-error",
        description="Authorization error type"
    )
    title: str = Field("Authorization Error", description="Error title")
    status: int = Field(403, description="HTTP status code")

class NotFoundError(ProblemDetail):
    """Not found error response"""
    type: HttpUrl = Field(
        "https://api.example.com/problems/not-found",
        description="Not found error type"
    )
    title: str = Field("Resource Not Found", description="Error title")
    status: int = Field(404, description="HTTP status code")

class RateLimitError(ProblemDetail):
    """Rate limit exceeded error response"""
    type: HttpUrl = Field(
        "https://api.example.com/problems/rate-limit-exceeded",
        description="Rate limit error type"
    )
    title: str = Field("Rate Limit Exceeded", description="Error title")
    status: int = Field(429, description="HTTP status code")
    retry_after: int = Field(
        ...,
        description="Number of seconds to wait before retrying"
    )
