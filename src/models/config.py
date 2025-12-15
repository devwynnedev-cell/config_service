from typing import Optional
from pydantic import BaseModel, Field

class ConfigurationBase(BaseModel):
    """Base model for configuration objects"""
    applicationId: str = Field(..., description="Unique identifier for the application")
    applicationName: str = Field(..., description="Name of the application")
    configurationName: str = Field(..., description="Name of the configuration")
    configurationDetails: str = Field(..., description="Configuration details in string format")
    description: Optional[str] = Field(None, description="Optional description of the configuration")

class ConfigurationCreate(ConfigurationBase):
    """Model for creating a new configuration"""
    pass

class ConfigurationUpdate(ConfigurationBase):
    """Model for updating an existing configuration"""
    pass

class ConfigurationResponse(ConfigurationBase):
    """Model for configuration responses"""
    pass

class ConfigurationList(BaseModel):
    """Model for list of configurations response"""
    configurations: list[ConfigurationResponse]
