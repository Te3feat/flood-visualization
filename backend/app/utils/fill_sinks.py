import numpy as np
from typing import List, Tuple, Optional


def fill_sinks_iterative(dem: np.ndarray,
               max_iterations: int = 100,
               flat_area_weight: float = 0.01) -> np.ndarray:
    """
    DEM填洼处理（增强型漫水填充法）

    改进点：
    1. 迭代填洼 - 反复处理直到没有新的凹陷
    2. 出口点检测 - 自动找边缘最低点或使用指定的出口点
    3. 平坦区处理 - 使用微小的权重避免平坦区阻断水流

    参数:
        dem: 原始DEM数组
        max_iterations: 最大迭代次数
        flat_area_weight: 平坦区高程偏移量（避免完全平坦）

    返回:
        填洼后的DEM数组
    """
    import heapq

    dem_copy = dem.copy()
    rows, cols = dem_copy.shape

    # 8个方向的偏移量
    directions = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]

    # 迭代填洼
    for iteration in range(max_iterations):
        filled_dem = _single_fill_pass(dem_copy, rows, cols, directions, flat_area_weight)

        # 检查是否有变化
        diff = np.sum(~np.isnan(filled_dem) & ~np.isnan(dem_copy) &
                      (filled_dem != dem_copy))
        if diff == 0:
            print(f"填洼完成于第 {iteration + 1} 次迭代")
            break

        dem_copy = filled_dem

    return filled_dem


def _single_fill_pass(dem: np.ndarray, rows: int, cols: int,
                      directions: List[Tuple[int, int]], flat_area_weight: float) -> np.ndarray:
    """
    单次填洼遍历
    """
    import heapq

    filled_dem = dem.copy()
    processed = np.zeros((rows, cols), dtype=bool)
    heap = []

    # 边缘像元作为种子点（边缘是天然的出口）
    for i in range(rows):
        for j in range(cols):
            if not np.isnan(dem[i, j]) and (i == 0 or i == rows - 1 or j == 0 or j == cols - 1):
                # 添加微小的权重使边缘更优先处理
                heapq.heappush(heap, (dem[i, j], i, j))
                processed[i, j] = True

    # BFS按高程从低到高处理
    while heap:
        elev, i, j = heapq.heappop(heap)

        # 检查8个邻居
        for di, dj in directions:
            ni, nj = i + di, j + dj

            if 0 <= ni < rows and 0 <= nj < cols and not processed[ni, nj] and not np.isnan(dem[ni, nj]):
                neighbor_elev = dem[ni, nj]

                # 如果邻居高程低于当前像元，则填平到当前像元的高程
                if neighbor_elev < elev:
                    # 添加平坦区处理：给填充后的高程加一个微小偏移
                    filled_dem[ni, nj] = elev + flat_area_weight
                else:
                    filled_dem[ni, nj] = neighbor_elev + flat_area_weight
                    heapq.heappush(heap, (filled_dem[ni, nj], ni, nj))

                processed[ni, nj] = True

    # 移除添加的偏移量
    filled_dem = np.where(filled_dem > 0, filled_dem - flat_area_weight, filled_dem)

    return filled_dem


def fill_sinks_with_outlets(dem: np.ndarray,
                             outlet_points: Optional[List[Tuple[int, int]]] = None,
                             max_iterations: int = 100,
                             flat_area_weight: float = 0.01) -> np.ndarray:
    """
    基于指定出口点的填洼处理

    参数:
        dem: 原始DEM数组
        outlet_points: 出口点列表 [(row, col), ...]，如果没有则使用边缘最低点
        max_iterations: 最大迭代次数
        flat_area_weight: 平坦区高程偏移量

    返回:
        填洼后的DEM数组
    """
    import heapq

    dem_copy = dem.copy()
    rows, cols = dem_copy.shape

    directions = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]

    # 如果没有指定出口点，自动找边缘最低点
    if not outlet_points:
        outlet_points = _find_lowest_edge_points(dem, num_points=5)

    print(f"使用 {len(outlet_points)} 个出口点进行填洼")

    # 迭代填洼
    for iteration in range(max_iterations):
        filled_dem = _fill_with_outlets(dem_copy, rows, cols, directions,
                                         outlet_points, flat_area_weight)

        # 检查是否有变化
        diff = np.sum(~np.isnan(filled_dem) & ~np.isnan(dem_copy) &
                      (filled_dem != dem_copy))
        if diff == 0:
            print(f"填洼完成于第 {iteration + 1} 次迭代")
            break

        dem_copy = filled_dem

    return filled_dem


def _find_lowest_edge_points(dem: np.ndarray, num_points: int = 5) -> List[Tuple[int, int]]:
    """
    找到DEM边缘最低的N个点作为出口点
    """
    rows, cols = dem.shape
    edge_elevations = []

    # 收集边缘像元
    for i in range(rows):
        for j in range(cols):
            if not np.isnan(dem[i, j]) and (i == 0 or i == rows - 1 or j == 0 or j == cols - 1):
                edge_elevations.append((dem[i, j], i, j))

    # 按高程排序，取最低的N个
    edge_elevations.sort(key=lambda x: x[0])
    return [(row, col) for _, row, col in edge_elevations[:num_points]]


def _fill_with_outlets(dem: np.ndarray, rows: int, cols: int,
                       directions: List[Tuple[int, int]],
                       outlet_points: List[Tuple[int, int]],
                       flat_area_weight: float) -> np.ndarray:
    """
    使用指定出口点进行单次填洼遍历
    """
    import heapq

    filled_dem = dem.copy()
    processed = np.zeros((rows, cols), dtype=bool)
    heap = []

    # 使用指定的出口点作为种子点
    for i, j in outlet_points:
        if 0 <= i < rows and 0 <= j < cols and not np.isnan(dem[i, j]):
            heapq.heappush(heap, (dem[i, j], i, j))
            processed[i, j] = True

    # BFS
    while heap:
        elev, i, j = heapq.heappop(heap)

        for di, dj in directions:
            ni, nj = i + di, j + dj

            if 0 <= ni < rows and 0 <= nj < cols and not processed[ni, nj] and not np.isnan(dem[ni, nj]):
                neighbor_elev = dem[ni, nj]

                if neighbor_elev < elev:
                    filled_dem[ni, nj] = elev + flat_area_weight
                else:
                    filled_dem[ni, nj] = neighbor_elev + flat_area_weight
                    heapq.heappush(heap, (filled_dem[ni, nj], ni, nj))

                processed[ni, nj] = True

    # 移除偏移量
    filled_dem = np.where(filled_dem > 0, filled_dem - flat_area_weight, filled_dem)

    return filled_dem


def fill_sinks_enhanced(dem: np.ndarray,
                        max_iterations: int = 100,
                        flat_area_weight: float = 0.01) -> np.ndarray:
    """
    兼容旧接口 - 调用增强版填洼
    """
    return fill_sinks_iterative(dem, max_iterations=max_iterations, flat_area_weight=flat_area_weight)


def fill_sinks(dem: np.ndarray) -> np.ndarray:
    """
    兼容旧接口 - 调用增强版填洼
    """
    return fill_sinks_iterative(dem, max_iterations=100, flat_area_weight=0.01)
