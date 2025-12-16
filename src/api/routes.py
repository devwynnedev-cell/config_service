from typing import List
from fastapi import APIRouter, Depends, Request, HTTPException

from models.config import (
    ConfigurationCreate,
    ConfigurationUpdate,
    ConfigurationResponse,
    ConfigurationList
)
from models.errors import RateLimitError
from services.storage import StorageService
from utils.rate_limiter import RateLimiter

router = APIRouter(prefix="/config")

# Initialize services
storage_service = StorageService()
rate_limiter = RateLimiter()

async def check_rate_limit(request: Request):
    """Dependency to check rate limit"""
    try:
        client_ip = request.client.host
        await rate_limiter.check_rate_limit(client_ip)
    except RateLimitError as e:
        raise HTTPException(status_code=429, detail=str(e))

@router.get(
    "",
    response_model=ConfigurationList,
    dependencies=[Depends(check_rate_limit)]
)
async def get_all_configurations():
    """
    Retrieve all configurations
    """
    configs = await storage_service.get_all_configs()
    return ConfigurationList(configurations=configs)

@router.get(
    "/{application_id}",
    response_model=ConfigurationList,
    dependencies=[Depends(check_rate_limit)]
)
async def get_application_configurations(
    application_id: str
):
    """
    Retrieve all configurations for an application
    """
    configs = await storage_service.get_app_configs(application_id)
    return ConfigurationList(configurations=configs)

@router.get(
    "/{application_id}/{configuration_name}",
    response_model=ConfigurationResponse,
    dependencies=[Depends(check_rate_limit)]
)
async def get_configuration(
    application_id: str,
    configuration_name: str
):
    """
    Retrieve a specific configuration
    """
    return await storage_service.get_config(application_id, configuration_name)

@router.post(
    "",
    response_model=ConfigurationResponse,
    status_code=201,
    dependencies=[Depends(check_rate_limit)]
)
async def create_configuration(
    config: ConfigurationCreate
):
    """
    Create a new configuration
    """
    return await storage_service.create_config(config)

@router.put(
    "/{application_id}/{configuration_name}",
    response_model=ConfigurationResponse,
    dependencies=[Depends(check_rate_limit)]
)
async def update_configuration(
    application_id: str,
    configuration_name: str,
    config: ConfigurationUpdate
):
    """
    Update an existing configuration
    """
    return await storage_service.update_config(application_id, configuration_name, config)

@router.delete(
    "/{application_id}/{configuration_name}",
    status_code=204,
    dependencies=[Depends(check_rate_limit)]
)
async def delete_configuration(
    application_id: str,
    configuration_name: str
):
    """
    Delete a configuration
    """
    await storage_service.delete_config(application_id, configuration_name)
