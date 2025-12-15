import pytest
import json
from pathlib import Path
import shutil
from fastapi import HTTPException

from src.services.storage import StorageService
from src.models.config import ConfigurationCreate, ConfigurationUpdate

@pytest.fixture
def storage_service(tmp_path):
    """Create a storage service with temporary directory"""
    return StorageService(data_dir=str(tmp_path))

@pytest.fixture
def test_config():
    """Create a test configuration"""
    return ConfigurationCreate(
        applicationId="test-app",
        applicationName="Test Application",
        configurationName="test-config",
        configurationDetails='{"key": "value"}',
        description="Test configuration"
    )

async def test_create_config(storage_service, test_config):
    """Test creating a new configuration"""
    response = await storage_service.create_config(test_config)
    assert response.applicationId == test_config.applicationId
    assert response.configurationName == test_config.configurationName
    
    # Verify file was created
    file_path = storage_service._get_app_path(test_config.applicationId)
    assert file_path.exists()
    
    # Verify content
    content = json.loads(file_path.read_text())
    assert test_config.configurationName in content
    assert content[test_config.configurationName]["configurationDetails"] == test_config.configurationDetails

async def test_get_config(storage_service, test_config):
    """Test retrieving a configuration"""
    # Create config first
    await storage_service.create_config(test_config)
    
    # Get config
    response = await storage_service.get_config(
        test_config.applicationId,
        test_config.configurationName
    )
    
    assert response.applicationId == test_config.applicationId
    assert response.configurationName == test_config.configurationName
    assert response.configurationDetails == test_config.configurationDetails

async def test_get_nonexistent_config(storage_service):
    """Test retrieving a non-existent configuration"""
    with pytest.raises(HTTPException) as exc:
        await storage_service.get_config("nonexistent-app", "nonexistent-config")
    assert exc.value.status_code == 404

async def test_update_config(storage_service, test_config):
    """Test updating a configuration"""
    # Create config first
    await storage_service.create_config(test_config)
    
    # Update config
    updated_config = ConfigurationUpdate(
        applicationId=test_config.applicationId,
        applicationName=test_config.applicationName,
        configurationName=test_config.configurationName,
        configurationDetails='{"key": "new-value"}',
        description="Updated configuration"
    )
    
    response = await storage_service.update_config(
        test_config.applicationId,
        test_config.configurationName,
        updated_config
    )
    
    assert response.configurationDetails == updated_config.configurationDetails
    assert response.description == updated_config.description

async def test_delete_config(storage_service, test_config):
    """Test deleting a configuration"""
    # Create config first
    await storage_service.create_config(test_config)
    
    # Delete config
    await storage_service.delete_config(
        test_config.applicationId,
        test_config.configurationName
    )
    
    # Verify config is deleted
    with pytest.raises(HTTPException) as exc:
        await storage_service.get_config(
            test_config.applicationId,
            test_config.configurationName
        )
    assert exc.value.status_code == 404

async def test_get_all_configs(storage_service, test_config):
    """Test retrieving all configurations"""
    # Create first config
    await storage_service.create_config(test_config)
    
    # Create second config
    second_config = ConfigurationCreate(
        applicationId="another-app",
        applicationName="Another Application",
        configurationName="another-config",
        configurationDetails='{"setting": "value"}',
        description="Another configuration"
    )
    await storage_service.create_config(second_config)
    
    # Get all configs
    configs = await storage_service.get_all_configs()
    
    assert len(configs) == 2
    config_names = {c.configurationName for c in configs}
    assert test_config.configurationName in config_names
    assert second_config.configurationName in config_names

async def test_get_app_configs(storage_service, test_config):
    """Test retrieving all configurations for an application"""
    # Create first config
    await storage_service.create_config(test_config)
    
    # Create second config for same app
    second_config = ConfigurationCreate(
        applicationId=test_config.applicationId,
        applicationName=test_config.applicationName,
        configurationName="second-config",
        configurationDetails='{"another": "setting"}',
        description="Second configuration"
    )
    await storage_service.create_config(second_config)
    
    # Get app configs
    configs = await storage_service.get_app_configs(test_config.applicationId)
    
    assert len(configs) == 2
    config_names = {c.configurationName for c in configs}
    assert test_config.configurationName in config_names
    assert second_config.configurationName in config_names

async def test_concurrent_access(storage_service, test_config):
    """Test concurrent access to configurations"""
    # Create initial config
    await storage_service.create_config(test_config)
    
    # Simulate concurrent updates
    import asyncio
    
    async def update_config(index: int):
        config = ConfigurationUpdate(
            applicationId=test_config.applicationId,
            applicationName=test_config.applicationName,
            configurationName=test_config.configurationName,
            configurationDetails=f'{{"value": {index}}}',
            description=f"Update {index}"
        )
        await storage_service.update_config(
            test_config.applicationId,
            test_config.configurationName,
            config
        )
    
    # Run multiple updates concurrently
    await asyncio.gather(*[update_config(i) for i in range(5)])
    
    # Verify final state
    config = await storage_service.get_config(
        test_config.applicationId,
        test_config.configurationName
    )
    assert json.loads(config.configurationDetails)["value"] in range(5)
