import pytest
from pydantic import ValidationError

from src.models.config import (
    ConfigurationBase,
    ConfigurationCreate,
    ConfigurationUpdate,
    ConfigurationResponse,
    ConfigurationList
)

def test_valid_configuration():
    """Test creating a valid configuration"""
    config_data = {
        "applicationId": "app123",
        "applicationName": "TestApp",
        "configurationName": "test-config",
        "configurationDetails": '{"key": "value"}',
        "description": "Test configuration"
    }
    
    config = ConfigurationBase(**config_data)
    assert config.applicationId == config_data["applicationId"]
    assert config.applicationName == config_data["applicationName"]
    assert config.configurationName == config_data["configurationName"]
    assert config.configurationDetails == config_data["configurationDetails"]
    assert config.description == config_data["description"]

def test_missing_required_fields():
    """Test validation error when required fields are missing"""
    with pytest.raises(ValidationError):
        ConfigurationBase(
            applicationId="app123",
            applicationName="TestApp"
            # Missing required fields
        )

def test_configuration_create():
    """Test creating a new configuration"""
    config_data = {
        "applicationId": "app123",
        "applicationName": "TestApp",
        "configurationName": "test-config",
        "configurationDetails": '{"key": "value"}',
        "description": "Test configuration"
    }
    
    config = ConfigurationCreate(**config_data)
    assert isinstance(config, ConfigurationCreate)
    assert config.dict() == config_data

def test_configuration_update():
    """Test updating a configuration"""
    config_data = {
        "applicationId": "app123",
        "applicationName": "TestApp",
        "configurationName": "test-config",
        "configurationDetails": '{"key": "new-value"}',
        "description": "Updated configuration"
    }
    
    config = ConfigurationUpdate(**config_data)
    assert isinstance(config, ConfigurationUpdate)
    assert config.dict() == config_data

def test_configuration_response():
    """Test configuration response model"""
    config_data = {
        "applicationId": "app123",
        "applicationName": "TestApp",
        "configurationName": "test-config",
        "configurationDetails": '{"key": "value"}',
        "description": "Test configuration"
    }
    
    config = ConfigurationResponse(**config_data)
    assert isinstance(config, ConfigurationResponse)
    assert config.dict() == config_data

def test_configuration_list():
    """Test configuration list model"""
    config_data = {
        "applicationId": "app123",
        "applicationName": "TestApp",
        "configurationName": "test-config",
        "configurationDetails": '{"key": "value"}',
        "description": "Test configuration"
    }
    
    config_list = ConfigurationList(configurations=[ConfigurationResponse(**config_data)])
    assert len(config_list.configurations) == 1
    assert config_list.configurations[0].dict() == config_data

def test_optional_description():
    """Test that description is optional"""
    config_data = {
        "applicationId": "app123",
        "applicationName": "TestApp",
        "configurationName": "test-config",
        "configurationDetails": '{"key": "value"}'
        # No description
    }
    
    config = ConfigurationBase(**config_data)
    assert config.description is None
