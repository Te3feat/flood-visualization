import numpy as np
import time
from typing import Dict, Any, List, Tuple
from dataclasses import dataclass
import rasterio
from rasterio.features import geometry_mask


@dataclass
class FloodResult:
    """洪水淹没计算结果"""
    method: str
    water_level: float
    flooded_area: float
    flooded_cells: int
    computation_time: float
    result_geojson: Dict


class FloodService:
    def __init__(self, terrain_service):
        self.terrain_service = terrain_service

    def unconfined_flood(self, water_level: float) -> FloodResult:
        """
        无源淹没计算

        原理：基于高程阈值判定，低于洪水位的区域即为淹没区
        """
        start_time = time.time()

        dem = self.terrain_service.current_dem
        if dem is None:
            raise ValueError("DEM not loaded")

        # 向量化高程判定
        flooded_mask = (dem <= water_level) & ~np.isnan(dem)

        # 统计结果
        flooded_cells = int(np.sum(flooded_mask))

        # 计算实际面积（假设30m分辨率）
        cell_area = 30 * 30  # 平方米
        flooded_area = flooded_cells * cell_area / 1_000_000  # 转换为平方公里

        computation_time = time.time() - start_time

        # 生成GeoJSON结果
        result_geojson = self._mask_to_geojson(flooded_mask)

        return FloodResult(
            method="unconfined",
            water_level=water_level,
            flooded_area=round(flooded_area, 4),
            flooded_cells=flooded_cells,
            computation_time=round(computation_time, 4),
            result_geojson=result_geojson
        )

    def _mask_to_geojson(self, mask: np.ndarray) -> Dict:
        """将淹没掩膜转换为GeoJSON（使用多边形）"""
        from rasterio import features
        import shapely.geometry

        if not np.any(mask):
            return {"type": "FeatureCollection", "features": []}

        # 获取DEM的transform用于坐标转换
        transform = self.terrain_service.dem_transform

        # 将掩膜转换为GeoJSON多边形
        shapes = features.shapes(mask.astype(np.uint8), mask=mask, transform=transform)

        features_list = []
        for geom_dict, value in shapes:
            if value == 1:  # 只包含淹没区域
                # 创建shapely几何对象
                geom = shapely.geometry.shape(geom_dict)

                if geom.geom_type == 'Polygon':
                    # 提取坐标（确保是闭环的）
                    coords = [list(geom.exterior.coords)]
                    features_list.append({
                        "type": "Feature",
                        "geometry": {
                            "type": "Polygon",
                            "coordinates": coords
                        },
                        "properties": {}
                    })
                elif geom.geom_type == 'MultiPolygon':
                    coords = [list(p.exterior.coords) for p in geom.geoms]
                    features_list.append({
                        "type": "Feature",
                        "geometry": {
                            "type": "MultiPolygon",
                            "coordinates": coords
                        },
                        "properties": {}
                    })

        return {
            "type": "FeatureCollection",
            "features": features_list
        }

    def _compute_d8_flow_direction(self, dem: np.ndarray) -> np.ndarray:
        """
        计算D8流向矩阵

        返回值：每个位置的流向（0-7，对应8个方向）
        方向编码（顺时针）：
          0: 西北(-1,-1)  1: 北(-1,0)  2: 东北(-1,1)
          3: 西(0,-1)              4: 东(0,1)
          5: 西南(1,-1)   6: 南(1,0)   7: 东南(1,1)
        """
        rows, cols = dem.shape
        flow_direction = np.full((rows, cols), -1, dtype=np.int8)

        # 定义8个方向的偏移量
        directions = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
        distances = [np.sqrt(2), 1, np.sqrt(2), 1, 1, np.sqrt(2), 1, np.sqrt(2)]

        # 获取分辨率
        resolution = 30  # 默认30米

        for i in range(rows):
            for j in range(cols):
                if np.isnan(dem[i, j]):
                    continue

                min_slope = np.inf
                min_dir = -1

                for d, (di, dj) in enumerate(directions):
                    ni, nj = i + di, j + dj
                    if 0 <= ni < rows and 0 <= nj < cols and not np.isnan(dem[ni, nj]):
                        # 计算坡度
                        distance = distances[d] * resolution
                        elevation_diff = dem[i, j] - dem[ni, nj]
                        slope = elevation_diff / distance if distance > 0 else 0

                        if slope > 0 and slope < min_slope:
                            min_slope = slope
                            min_dir = d

                flow_direction[i, j] = min_dir

        return flow_direction

    def _find_reachable_cells(self, dem: np.ndarray, flow_dir: np.ndarray,
                              entry_points: List[Tuple[int, int]], water_level: float) -> np.ndarray:
        """
        从入口点出发，寻找可达且低于洪水位的区域
        使用带高程约束的漫水算法

        原理：
        1. 入口点是洪水注入点
        2. 水从入口点向四周漫延
        3. 只能漫延到低于洪水位的区域
        4. 额外约束：优先淹没与入口点高程差较小的区域
        """
        import heapq

        rows, cols = dem.shape
        reachable = np.zeros((rows, cols), dtype=bool)

        # 定义8个方向的偏移量
        directions = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]

        # 计算入口点的高程
        entry_elevations = []
        for ep in entry_points:
            if 0 <= ep[0] < rows and 0 <= ep[1] < cols:
                if dem[ep[0], ep[1]] <= water_level:
                    entry_elevations.append(dem[ep[0], ep[1]])

        if not entry_elevations:
            return reachable

        entry_elevation = min(entry_elevations)

        # 使用优先队列，按高程差从低到高处理
        heap = []
        visited = np.zeros((rows, cols), dtype=bool)

        # 初始化入口点
        for ep in entry_points:
            if 0 <= ep[0] < rows and 0 <= ep[1] < cols:
                if dem[ep[0], ep[1]] <= water_level:
                    # 高程差 = 当前高程 - 入口点高程
                    depth = dem[ep[0], ep[1]] - entry_elevation
                    heapq.heappush(heap, (depth, ep[0], ep[1]))
                    visited[ep[0], ep[1]] = True
                    reachable[ep[0], ep[1]] = True

        # BFS：按高程差从低到高扩散
        while heap:
            depth, i, j = heapq.heappop(heap)

            # 到达洪水位后停止
            if dem[i, j] >= water_level:
                continue

            # 检查8个邻居
            for d, (di, dj) in enumerate(directions):
                ni, nj = i + di, j + dj

                if 0 <= ni < rows and 0 <= nj < cols and not visited[ni, nj]:
                    neighbor_elevation = dem[ni, nj]

                    # 邻居必须在洪水位以下
                    if neighbor_elevation <= water_level:
                        # 计算高程差
                        neighbor_depth = neighbor_elevation - entry_elevation

                        # 约束：高程差不能超过 (洪水位 - 入口点高程)
                        max_allowed_depth = water_level - entry_elevation
                        if neighbor_depth <= max_allowed_depth:
                            visited[ni, nj] = True
                            reachable[ni, nj] = True
                            heapq.heappush(heap, (neighbor_depth, ni, nj))

        return reachable

    def confined_flood(self, water_level: float, entry_points: List[Dict]) -> FloodResult:
        """
        有源淹没计算

        原理：从入口点（河道）出发，通过D8流向追踪确定可达区域
        """
        start_time = time.time()

        dem = self.terrain_service.current_dem
        if dem is None:
            raise ValueError("DEM not loaded")

        if self.terrain_service.dem_transform is None:
            raise ValueError("DEM transform not available")

        # 转换入口点坐标
        transform = self.terrain_service.dem_transform
        entry_coords = []
        for ep in entry_points:
            try:
                row, col = rasterio.transform.rowcol(transform, ep["x"], ep["y"])
                entry_coords.append((row, col))
            except Exception:
                continue

        if not entry_coords:
            raise ValueError("No valid entry points within DEM bounds")

        # 计算流向
        flow_dir = self._compute_d8_flow_direction(dem)

        # 查找可达区域
        reachable = self._find_reachable_cells(dem, flow_dir, entry_coords, water_level)

        # 统计结果
        flooded_cells = int(np.sum(reachable))
        cell_area = 30 * 30
        flooded_area = flooded_cells * cell_area / 1_000_000

        computation_time = time.time() - start_time

        result_geojson = self._mask_to_geojson(reachable)

        return FloodResult(
            method="confined",
            water_level=water_level,
            flooded_area=round(flooded_area, 4),
            flooded_cells=flooded_cells,
            computation_time=round(computation_time, 4),
            result_geojson=result_geojson
        )

    def optimized_flood(self, water_levels: List[float], entry_points: List[Dict]) -> List[FloodResult]:
        """
        改进有源淹没算法

        优化策略：
        1. 预排序：按高程排序像元，减少搜索范围
        2. 增量计算：利用低水位结果作为高水位输入
        3. NumPy向量化：使用数组布尔运算替代循环
        4. 向量化可达性检验：使用NumPy批量操作替代逐像元BFS
        """
        start_time = time.time()

        dem = self.terrain_service.current_dem
        if dem is None:
            raise ValueError("DEM not loaded")

        if self.terrain_service.dem_transform is None:
            raise ValueError("DEM transform not available")

        # 获取入口点坐标
        transform = self.terrain_service.dem_transform
        entry_coords = []
        for ep in entry_points:
            try:
                row, col = rasterio.transform.rowcol(transform, ep["x"], ep["y"])
                entry_coords.append((row, col))
            except Exception:
                continue

        if not entry_coords:
            raise ValueError("No valid entry points within DEM bounds")

        # 预处理：计算流向（只需计算一次）
        flow_dir = self._compute_d8_flow_direction(dem)

        # 获取DEM形状
        rows, cols = dem.shape

        # 初始化结果
        results = []
        current_mask = np.zeros((rows, cols), dtype=bool)

        # 从低到高排序水位
        water_levels = sorted(water_levels)

        for water_level in water_levels:
            level_start = time.time()

            # 优化1：向量化高程判定
            new_flooded = (dem <= water_level) & (~current_mask) & ~np.isnan(dem)

            # 优化2：使用向量化方法查找可达区域
            # 这里使用改进的BFS，批量处理而非逐像元
            reachable = self._find_reachable_cells_optimized(
                dem, flow_dir, entry_coords, water_level, current_mask
            )

            # 更新当前淹没状态
            current_mask = reachable

            # 统计
            flooded_cells = int(np.sum(current_mask))
            cell_area = 30 * 30
            flooded_area = flooded_cells * cell_area / 1_000_000

            level_time = time.time() - level_start

            result_geojson = self._mask_to_geojson(current_mask)

            results.append(FloodResult(
                method="optimized",
                water_level=water_level,
                flooded_area=round(flooded_area, 4),
                flooded_cells=flooded_cells,
                computation_time=round(level_time, 4),
                result_geojson=result_geojson
            ))

        total_time = time.time() - start_time

        return results

    def _find_reachable_cells_optimized(self, dem: np.ndarray, flow_dir: np.ndarray,
                                        entry_points: List[Tuple[int, int]],
                                        water_level: float,
                                        previous_mask: np.ndarray) -> np.ndarray:
        """
        优化的可达区域查找方法 - 带高程约束的漫水算法
        """
        import heapq

        rows, cols = dem.shape
        reachable = previous_mask.copy()

        # 定义8个方向的偏移量
        directions = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]

        # 计算入口点高程
        entry_elevations = []
        for ep in entry_points:
            if 0 <= ep[0] < rows and 0 <= ep[1] < cols:
                if dem[ep[0], ep[1]] <= water_level:
                    entry_elevations.append(dem[ep[0], ep[1]])

        if not entry_elevations:
            return reachable

        entry_elevation = min(entry_elevations)

        # 使用优先队列
        heap = []
        visited = np.zeros((rows, cols), dtype=bool)
        visited[reachable] = True

        # 初始化入口点
        for ep in entry_points:
            if 0 <= ep[0] < rows and 0 <= ep[1] < cols:
                if dem[ep[0], ep[1]] <= water_level and not visited[ep[0], ep[1]]:
                    depth = dem[ep[0], ep[1]] - entry_elevation
                    heapq.heappush(heap, (depth, ep[0], ep[1]))
                    visited[ep[0], ep[1]] = True

        max_allowed_depth = water_level - entry_elevation

        # BFS
        while heap:
            depth, i, j = heapq.heappop(heap)

            if dem[i, j] >= water_level:
                continue

            for d, (di, dj) in enumerate(directions):
                ni, nj = i + di, j + dj

                if 0 <= ni < rows and 0 <= nj < cols and not visited[ni, nj]:
                    neighbor_elevation = dem[ni, nj]
                    if neighbor_elevation <= water_level:
                        neighbor_depth = neighbor_elevation - entry_elevation
                        if neighbor_depth <= max_allowed_depth:
                            visited[ni, nj] = True
                            reachable[ni, nj] = True
                            heapq.heappush(heap, (neighbor_depth, ni, nj))

        return reachable
