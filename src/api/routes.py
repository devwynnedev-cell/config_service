from typing import List
from fastapi import APIRouter, Depends, Request, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from ..models.config import (
    ConfigurationCreate,
    ConfigurationUpdate,
    ConfigurationResponse,
    ConfigurationList
)
from ..services.storage import StorageService
from ..services.auth import AuthService
from ..utils.rate_limiter import RateLimiter

router = APIRouter(prefix="/config")
security = HTTPBearer()

# Initialize services
storage_service = StorageService()
auth_service = AuthService()
rate_limiter = RateLimiter()

async def check_rate_limit(request: Request):
    """Dependency to check rate limit"""
    client_ip = request.client.host
    await rate_limiter.check_rate_limit(client_ip)

@router.get(
    "",
    response_model=ConfigurationList,
    dependencies=[Depends(check_rate_limit)]
)
async def get_all_configurations(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    """
    Retrieve all configurations
    Requires config:read scope
    """
    await auth_service.verify_read_access(credentials)
    configs = await storage_service.get_all_configs()
    return ConfigurationList(configurations=configs)

@router.get(
    "/{application_id}",
    response_model=ConfigurationList,
    dependencies=[Depends(check_rate_limit)]
)
async def get_application_configurations(
    application_id: str,
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    """
    Retrieve all configurations for an application
    Requires config:read scope
    """
    await auth_service.verify_read_access(credentials)
    configs = await storage_service.get_app_configs(application_id)
    return ConfigurationList(configurations=configs)

@router.get(
    "/{application_id}/{configuration_name}",
    response_model=ConfigurationResponse,
    dependencies=[Depends(check_rate_limit)]
)
async def get_configuration(
    application_id: str,
    configuration_name: str,
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    """
    Retrieve a specific configuration
    Requires config:read scope
    """
    await auth_service.verify_read_access(credentials)
    return await storage_service.get_config(application_id, configuration_name)

@router.post(
    "",
    response_model=ConfigurationResponse,
    status_code=201,
    dependencies=[Depends(check_rate_limit)]
)
async def create_configuration(
    config: ConfigurationCreate,
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    """
    Create a new configuration
    Requires config:write scope
    """
    await auth_service.verify_write_access(credentials)
    return await storage_service.create_config(config)

@router.put(
    "/{application_id}/{configuration_name}",
    response_model=ConfigurationResponse,
    dependencies=[Depends(check_rate_limit)]
)
async def update_configuration(
    application_id: str,
    configuration_name: str,
    config: ConfigurationUpdate,
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    """
    Update an existing configuration
    Requires config:write scope
    """
    await auth_service.verify_write_access(credentials)
    return await storage_service.update_config(application_id, configuration_name, config)

@router.delete(
    "/{application_id}/{configuration_name}",
    status_code=204,
    dependencies=[Depends(check_rate_limit)]
)
async def delete_configuration(
    application_id: str,
    configuration_name: str,
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    """
    Delete a configuration
    Requires config:write scope
    """
    await auth_service.verify_write_access(credentials)
    await storage_service.delete_config(application_id, configuration_name)
