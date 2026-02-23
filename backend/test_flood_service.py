import numpy as np
import sys
sys.path.insert(0, '/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/backend')

from app.services.flood_service import FloodService, FloodResult
from app.services.terrain_service import TerrainService


# 创建模拟的TerrainService
class MockTerrainService:
    def __init__(self):
        # 创建测试DEM数据：100x100，高程400-500米
        x = np.linspace(0, 99, 100)
        y = np.linspace(0, 99, 100)
        X, Y = np.meshgrid(x, y)
        self.current_dem = 400 + np.sin(X/10) * 20 + np.cos(Y/10) * 20 + np.random.rand(100, 100) * 10
        self.dem_transform = None  # 测试时不使用transform


terrain_service = MockTerrainService()
flood_service = FloodService(terrain_service)

# 测试无源淹没
result = flood_service.unconfined_flood(450)

print(f"洪水位: {result.water_level}m")
print(f"淹没面积: {result.flooded_area} km²")
print(f"淹没像元数: {result.flooded_cells}")
print(f"计算时间: {result.computation_time}s")
print(f"结果JSON特征数: {len(result.result_geojson.get('features', []))}")
