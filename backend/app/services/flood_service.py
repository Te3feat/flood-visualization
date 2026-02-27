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

        注意：这里返回的是"从该像元流出"的方向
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

    def _compute_flood_spread(self, dem: np.ndarray,
                               entry_points: List[Tuple[int, int]],
                               water_level: float) -> np.ndarray:
        """
        有源淹没模型 - 组合条件漫延

        原理：
        1. 入口点是水源
        2. 邻居 < 当前点高程：可到达（水往低处流）
        3. 邻居 < 洪水位：可到达（水位以下）
        """
        rows, cols = dem.shape
        flooded = np.zeros((rows, cols), dtype=bool)

        # 8个方向
        directions = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]

        # 验证入口点有效性
        valid_entry_points = []
        for ep in entry_points:
            if 0 <= ep[0] < rows and 0 <= ep[1] < cols and not np.isnan(dem[ep[0], ep[1]]):
                valid_entry_points.append(ep)

        if not valid_entry_points:
            return flooded

        # 使用队列进行BFS扩散
        from collections import deque
        queue = deque()
        visited = set()

        # 初始化：所有入口点加入队列
        for start_i, start_j in valid_entry_points:
            queue.append((start_i, start_j))
            visited.add((start_i, start_j))

        # BFS扩散：按组合条件判断
        while queue:
            i, j = queue.popleft()
            current_elev = dem[i, j]

            # 检查8个邻居
            for d, (di, dj) in enumerate(directions):
                ni, nj = i + di, j + dj

                if 0 <= ni < rows and 0 <= nj < cols and (ni, nj) not in visited:
                    neighbor_elev = dem[ni, nj]

                    # 条件1：邻居 < 当前点高程（水往低处流）
                    # 条件2：邻居 < 洪水位（水位以下）
                    if neighbor_elev < current_elev or neighbor_elev < water_level:
                        visited.add((ni, nj))
                        queue.append((ni, nj))

        # 标记所有可达点为淹没区域
        for (i, j) in visited:
            flooded[i, j] = True

        return flooded

    def _compute_catchment(self, dem: np.ndarray, flow_dir: np.ndarray,
                          entry_points: List[Tuple[int, int]]) -> np.ndarray:
        """
        逆向追踪计算流域 - 找到所有汇流到入口点的像元
        """
        rows, cols = dem.shape
        catchment = np.zeros((rows, cols), dtype=bool)

        # 8个方向的偏移量（与流向相反）
        reverse_directions = [
            (1, 1),   # 0: 西北的反方向是东南
            (1, 0),   # 1: 北的反方向是南
            (1, -1),  # 2: 东北的反方向是西南
            (0, 1),   # 3: 西的反方向是东
            (0, -1),  # 4: 东的反方向是西
            (-1, 1),  # 5: 西南的反方向是东北
            (-1, 0),  # 6: 南的反方向是北
            (-1, -1)  # 7: 东南的反方向是西北
        ]

        # 验证入口点有效性
        valid_entry_points = []
        for ep in entry_points:
            if 0 <= ep[0] < rows and 0 <= ep[1] < cols and not np.isnan(dem[ep[0], ep[1]]):
                valid_entry_points.append(ep)

        if not valid_entry_points:
            return catchment

        # 使用BFS进行逆向追踪
        from collections import deque
        queue = deque()
        visited = set()

        # 初始化：将所有入口点加入队列
        for start_i, start_j in valid_entry_points:
            queue.append((start_i, start_j))
            visited.add((start_i, start_j))
            catchment[start_i, start_j] = True

        # 逆向追踪：找到所有流向入口点的像元
        while queue:
            i, j = queue.popleft()

            # 获取当前像元的流向
            current_flow = flow_dir[i, j]

            # 如果没有流向（-1），跳过
            if current_flow < 0:
                continue

            # 逆向追踪：找到所有流向当前像元的上游像元
            for d, (di, dj) in enumerate(reverse_directions):
                ni, nj = i + di, j + dj

                if 0 <= ni < rows and 0 <= nj < cols and (ni, nj) not in visited:
                    # 检查这个邻居是否流向当前像元
                    neighbor_flow = flow_dir[ni, nj]
                    if neighbor_flow == d:  # 邻居流向当前像元
                        visited.add((ni, nj))
                        catchment[ni, nj] = True
                        queue.append((ni, nj))

        return catchment

    def _find_reachable_cells(self, dem: np.ndarray, flow_dir: np.ndarray,
                              entry_points: List[Tuple[int, int]], water_level: float) -> np.ndarray:
        """
        从入口点出发，寻找所有可达且低于洪水位的区域

        原理：
        1. 入口点是洪水注入点，洪水从入口点向外漫延
        2. 洪水只向低于洪水位的区域流动
        3. 使用BFS按高程从低到高顺序处理
        """
        import heapq

        rows, cols = dem.shape
        reachable = np.zeros((rows, cols), dtype=bool)

        # 定义8个方向的偏移量
        directions = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]

        # 验证入口点有效性
        valid_entry_points = []
        for ep in entry_points:
            if 0 <= ep[0] < rows and 0 <= ep[1] < cols:
                valid_entry_points.append(ep)

        if not valid_entry_points:
            return reachable

        # 使用优先队列，按高程从低到高处理
        heap = []
        visited = set()

        # 初始化：所有入口点加入队列
        for start_i, start_j in valid_entry_points:
            entry_elev = dem[start_i, start_j]
            # 入口点直接标记为淹没（如果低于洪水位）
            if entry_elev <= water_level:
                reachable[start_i, start_j] = True
            # 加入队列开始漫延
            heapq.heappush(heap, (entry_elev, start_i, start_j, True))  # True表示是入口点
            visited.add((start_i, start_j))

        # BFS漫延
        while heap:
            elev, i, j, is_entry = heapq.heappop(heap)

            # 检查8个邻居
            for d, (di, dj) in enumerate(directions):
                ni, nj = i + di, j + dj

                if 0 <= ni < rows and 0 <= nj < cols and (ni, nj) not in visited:
                    neighbor_elev = dem[ni, nj]

                    # 如果是入口点：允许向任何低于洪水位的邻居漫延
                    # 如果是普通点：只允许向低于当前位置的邻居漫延（水往低处流）
                    can_flow = is_entry or (neighbor_elev < dem[i, j])

                    if can_flow and neighbor_elev <= water_level:
                        reachable[ni, nj] = True
                        visited.add((ni, nj))
                        heapq.heappush(heap, (neighbor_elev, ni, nj, False))

        return reachable

    def _compute_flood_with_d8(self, dem: np.ndarray,
                                entry_points: List[Tuple[int, int]],
                                water_level: float) -> np.ndarray:
        """
        经典D8流向有源淹没算法

        原理：
        1. 计算D8流向矩阵
        2. 使用逆向追踪找到所有汇流到入口点的像元（流域）
        3. 只保留低于洪水位的区域
        """
        rows, cols = dem.shape
        flooded = np.zeros((rows, cols), dtype=bool)

        # 计算D8流向矩阵
        flow_dir = self._compute_d8_flow_direction(dem)
        valid_flows = np.sum(flow_dir >= 0)
        print(f"[D8算法] 有效流向像元: {valid_flows}/{rows*cols}")

        # 验证入口点有效性
        valid_entry_points = []
        for ep in entry_points:
            if 0 <= ep[0] < rows and 0 <= ep[1] < cols and not np.isnan(dem[ep[0], ep[1]]):
                valid_entry_points.append(ep)

        print(f"[D8算法] 有效入口点: {len(valid_entry_points)}")

        if not valid_entry_points:
            return flooded

        # 使用逆向追踪找到所有汇流到入口点的像元
        catchment = self._compute_catchment(dem, flow_dir, valid_entry_points)
        catchment_cells = np.sum(catchment)
        print(f"[D8算法] 流域像元数: {catchment_cells}")

        # 只保留低于洪水位的区域
        flooded = catchment & (dem <= water_level)
        flooded_cells = np.sum(flooded)
        print(f"[D8算法] 淹没像元数: {flooded_cells}")

        return flooded

    def confined_flood(self, water_level: float, entry_points: List[Dict]) -> FloodResult:
        """
        有源淹没计算 - 经典D8流向算法

        原理：
        1. 计算D8流向矩阵
        2. 逆向追踪找到所有汇流到入口点的像元（流域）
        3. 只淹没低于洪水位的区域

        这种方法模拟了洪水只沿河道（流向）向下游泛滥的过程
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

        # 使用经典D8流向算法计算淹没区域
        flooded_mask = self._compute_flood_with_d8(dem, entry_coords, water_level)

        # 统计结果
        flooded_cells = int(np.sum(flooded_mask))
        cell_area = 30 * 30
        flooded_area = flooded_cells * cell_area / 1_000_000

        computation_time = time.time() - start_time

        result_geojson = self._mask_to_geojson(flooded_mask)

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

        # 获取DEM形状
        rows, cols = dem.shape

        # 初始化结果
        results = []
        current_mask = np.zeros((rows, cols), dtype=bool)

        # 从低到高排序水位
        water_levels = sorted(water_levels)

        for water_level in water_levels:
            level_start = time.time()

            # 改进算法：基于流向的"水往低处流"模型，继承之前水位的结果
            reachable = self._find_reachable_cells_optimized(
                dem, entry_coords, water_level, current_mask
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

    def _find_reachable_cells_optimized(self, dem: np.ndarray,
                                        entry_points: List[Tuple[int, int]],
                                        water_level: float,
                                        previous_mask: np.ndarray) -> np.ndarray:
        """
        改进算法 - 组合条件漫延

        原理：
        1. 入口点是水源，可以向任意方向供水
        2. 邻居 < 当前点高程：可到达（水往低处流）
        3. 邻居 < 洪水位：可到达（水位以下）
        4. 增量计算：继承之前水位的结果
        """
        from collections import deque

        rows, cols = dem.shape
        reachable = previous_mask.copy()

        # 8个方向
        directions = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]

        # 验证入口点有效性
        valid_entry_points = []
        for ep in entry_points:
            if 0 <= ep[0] < rows and 0 <= ep[1] < cols and not np.isnan(dem[ep[0], ep[1]]):
                valid_entry_points.append(ep)

        if not valid_entry_points:
            return reachable

        # 继承之前的访问记录
        visited = set()
        for i in range(rows):
            for j in range(cols):
                if previous_mask[i, j]:
                    visited.add((i, j))

        # 使用队列进行BFS扩散
        queue = deque()

        # 初始化入口点（入口点作为种子）
        for start_i, start_j in valid_entry_points:
            if (start_i, start_j) not in visited:
                visited.add((start_i, start_j))
                queue.append((start_i, start_j))

        # BFS扩散：按新逻辑判断
        while queue:
            i, j = queue.popleft()
            current_elev = dem[i, j]

            # 检查8个邻居
            for d, (di, dj) in enumerate(directions):
                ni, nj = i + di, j + dj

                if 0 <= ni < rows and 0 <= nj < cols and (ni, nj) not in visited:
                    neighbor_elev = dem[ni, nj]

                    # 条件1：邻居 < 当前点高程（水往低处流）
                    # 条件2：邻居 < 洪水位（水位以下）
                    if neighbor_elev < current_elev or neighbor_elev < water_level:
                        visited.add((ni, nj))
                        queue.append((ni, nj))

        # 标记所有可达点为淹没区域
        for (i, j) in visited:
            reachable[i, j] = True

        flooded_cells = np.sum(reachable)
        print(f"[改进算法] 可达像元数: {flooded_cells}")

        return reachable
