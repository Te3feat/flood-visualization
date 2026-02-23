# 共享服务单例
from app.services.terrain_service import TerrainService
from app.services.flood_service import FloodService
from app.config import settings

# 全局单例实例
_terrain_service = None
_flood_service = None

def get_terrain_service():
    global _terrain_service
    if _terrain_service is None:
        _terrain_service = TerrainService(settings.data_dir)
    return _terrain_service

def get_flood_service():
    global _flood_service
    if _flood_service is None:
        _flood_service = FloodService(get_terrain_service())
    return _flood_service
