import json
import os
from typing import List, Optional
from pathlib import Path
import asyncio
from fastapi import HTTPException

from ..models.config import ConfigurationBase, ConfigurationCreate, ConfigurationUpdate, ConfigurationResponse

class StorageService:
    """File-based storage service for configuration data"""
    
    def __init__(self, data_dir: str = "data"):
        """Initialize storage service with data directory"""
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self._locks = {}  # Dictionary to store locks for each application

    def _get_app_path(self, application_id: str) -> Path:
        """Get the path for an application's configuration file"""
        return self.data_dir / f"{application_id}.json"

    async def _get_app_lock(self, application_id: str) -> asyncio.Lock:
        """Get or create a lock for an application"""
        if application_id not in self._locks:
            self._locks[application_id] = asyncio.Lock()
        return self._locks[application_id]

    async def _read_app_config(self, application_id: str) -> dict:
        """Read configuration data for an application"""
        file_path = self._get_app_path(application_id)
        try:
            if file_path.exists():
                async with await self._get_app_lock(application_id):
                    content = file_path.read_text()
                    return json.loads(content)
            return {}
        except json.JSONDecodeError:
            raise HTTPException(
                status_code=500,
                detail=f"Error reading configuration for application {application_id}"
            )

    async def _write_app_config(self, application_id: str, data: dict):
        """Write configuration data for an application"""
        file_path = self._get_app_path(application_id)
        async with await self._get_app_lock(application_id):
            file_path.write_text(json.dumps(data, indent=2))

    async def get_all_configs(self) -> List[ConfigurationResponse]:
        """Retrieve all configurations"""
        configs = []
        for file_path in self.data_dir.glob("*.json"):
            app_id = file_path.stem
            app_configs = await self._read_app_config(app_id)
            configs.extend(app_configs.values())
        return [ConfigurationResponse(**config) for config in configs]

    async def get_app_configs(self, application_id: str) -> List[ConfigurationResponse]:
        """Retrieve all configurations for an application"""
        configs = await self._read_app_config(application_id)
        return [ConfigurationResponse(**config) for config in configs.values()]

    async def get_config(self, application_id: str, config_name: str) -> Optional[ConfigurationResponse]:
        """Retrieve a specific configuration"""
        configs = await self._read_app_config(application_id)
        config = configs.get(config_name)
        if not config:
            raise HTTPException(
                status_code=404,
                detail=f"Configuration {config_name} not found for application {application_id}"
            )
        return ConfigurationResponse(**config)

    async def create_config(self, config: ConfigurationCreate) -> ConfigurationResponse:
        """Create a new configuration"""
        configs = await self._read_app_config(config.applicationId)
        
        if config.configurationName in configs:
            raise HTTPException(
                status_code=409,
                detail=f"Configuration {config.configurationName} already exists"
            )

        configs[config.configurationName] = config.dict()
        await self._write_app_config(config.applicationId, configs)
        return ConfigurationResponse(**config.dict())

    async def update_config(
        self, application_id: str, config_name: str, config: ConfigurationUpdate
    ) -> ConfigurationResponse:
        """Update an existing configuration"""
        configs = await self._read_app_config(application_id)
        
        if config_name not in configs:
            raise HTTPException(
                status_code=404,
                detail=f"Configuration {config_name} not found"
            )

        configs[config_name] = config.dict()
        await self._write_app_config(application_id, configs)
        return ConfigurationResponse(**config.dict())

    async def delete_config(self, application_id: str, config_name: str):
        """Delete a configuration"""
        configs = await self._read_app_config(application_id)
        
        if config_name not in configs:
            raise HTTPException(
                status_code=404,
                detail=f"Configuration {config_name} not found"
            )

        del configs[config_name]
        await self._write_app_config(application_id, configs)
