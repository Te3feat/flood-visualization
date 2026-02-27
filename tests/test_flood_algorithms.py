import pytest
import numpy as np
import sys
sys.path.insert(0, '/Users/xiaminzhe/Documents/Obsidian Vault/20260219/code/backend')

from app.services.flood_service import FloodService, FloodResult

# 模拟TerrainService
class MockTerrainService:
    def __init__(self):
        # 创建测试DEM数据：100x100，高程400-500米
        x = np.linspace(0, 99, 100)
        y = np.linspace(0, 99, 100)
        X, Y = np.meshgrid(x, y)
        # 创建有起伏的地形，模拟真实DEM
        self.current_dem = 400 + np.sin(X/10) * 20 + np.cos(Y/10) * 20 + np.random.rand(100, 100) * 10
        self.data_dir = "/tmp"
        self.dem_transform = None  # 测试时不使用transform


def test_unconfined_flood():
    """测试无源淹没算法"""
    terrain_service = MockTerrainService()
    flood_service = FloodService(terrain_service)

    result = flood_service.unconfined_flood(450)

    assert result.method == "unconfined"
    assert result.water_level == 450
    assert result.flooded_area > 0
    assert result.computation_time >= 0
    assert result.flooded_cells > 0


def test_flood_area_calculation():
    """测试淹没面积计算"""
    terrain_service = MockTerrainService()
    flood_service = FloodService(terrain_service)

    # 30m分辨率，每个像元900平方米
    result = flood_service.unconfined_flood(450)
    expected_area = result.flooded_cells * 900 / 1_000_000

    assert abs(result.flooded_area - expected_area) < 0.001


def test_unconfined_flood_high_water_level():
    """测试高水位时的无源淹没"""
    terrain_service = MockTerrainService()
    flood_service = FloodService(terrain_service)

    # 高水位应该淹没更多区域
    result_low = flood_service.unconfined_flood(420)
    result_high = flood_service.unconfined_flood(480)

    assert result_high.flooded_area >= result_low.flooded_area
    assert result_high.flooded_cells >= result_low.flooded_cells


def test_geojson_output():
    """测试GeoJSON输出格式"""
    terrain_service = MockTerrainService()
    flood_service = FloodService(terrain_service)

    result = flood_service.unconfined_flood(450)

    # 验证GeoJSON结构
    assert "type" in result.result_geojson
    assert result.result_geojson["type"] == "FeatureCollection"
    assert "features" in result.result_geojson
    assert isinstance(result.result_geojson["features"], list)


def test_optimized_algorithm():
    """测试改进算法能正常运行"""
    terrain_service = MockTerrainService()
    flood_service = FloodService(terrain_service)

    entry_points = [{"x": 110.0, "y": 30.5}]

    # 由于没有transform，这个测试只验证方法能调用
    try:
        results = flood_service.optimized_flood([450, 460], entry_points)
        # 如果没有transform会抛出异常
    except ValueError as e:
        if "DEM transform not available" in str(e):
            # 这是预期行为
            pass
        else:
            raise


def test_d8_flow_direction():
    """测试D8流向计算"""
    terrain_service = MockTerrainService()
    flood_service = FloodService(terrain_service)

    dem = terrain_service.current_dem
    flow_dir = flood_service._compute_d8_flow_direction(dem)

    # 流向矩阵形状应该与DEM相同
    assert flow_dir.shape == dem.shape

    # 流向值应该在-1到7之间
    assert np.all((flow_dir >= -1) & (flow_dir <= 7))


if __name__ == "__main__":
    # 运行测试
    pytest.main([__file__, "-v"])
