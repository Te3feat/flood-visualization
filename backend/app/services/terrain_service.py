import rasterio
import numpy as np
from pathlib import Path
from typing import Dict, Any, Tuple

class TerrainService:
    def __init__(self, data_dir: str):
        self.data_dir = Path(data_dir)
        self.current_dem = None
        self.dem_metadata = {}
        self.dem_transform = None

    def load_dem(self, dem_path: str) -> Dict[str, Any]:
        """加载DEM数据"""
        full_path = self.data_dir / dem_path if not Path(dem_path).is_absolute() else Path(dem_path)

        with rasterio.open(full_path) as src:
            # 读取DEM数据
            dem_array = src.read(1)

            # 获取元数据
            self.dem_metadata = {
                "width": src.width,
                "height": src.height,
                "crs": str(src.crs),
                "transform": list(src.transform),
                "bounds": {
                    "left": src.bounds.left,
                    "right": src.bounds.right,
                    "top": src.bounds.top,
                    "bottom": src.bounds.bottom
                },
                "nodata": src.nodata,
                "res": src.res
            }

            self.dem_transform = src.transform
            self.current_dem = dem_array

            # 处理nodata值
            if src.nodata is not None:
                dem_array = np.where(dem_array == src.nodata, np.nan, dem_array)
                self.current_dem = dem_array

            return {
                "status": "success",
                "metadata": self.dem_metadata,
                "min_elevation": float(np.nanmin(dem_array)),
                "max_elevation": float(np.nanmax(dem_array))
            }

    def get_elevation_at_point(self, lon: float, lat: float) -> float:
        """获取指定经纬度的高程"""
        if self.current_dem is None:
            raise ValueError("DEM not loaded")

        if self.dem_transform is None:
            raise ValueError("DEM transform not available")

        # 从经纬度转换到行列号
        row, col = rasterio.transform.rowcol(self.dem_transform, lon, lat)

        if 0 <= row < self.current_dem.shape[0] and 0 <= col < self.current_dem.shape[1]:
            return float(self.current_dem[row, col])
        return None

    def get_lowest_point(self) -> Dict[str, float]:
        """获取DEM中的最低点位置和经纬度"""
        if self.current_dem is None:
            raise ValueError("DEM not loaded")

        if self.dem_transform is None:
            raise ValueError("DEM transform not available")

        # 找到最低点的行列号
        min_val = np.nanmin(self.current_dem)
        min_idx = np.where(self.current_dem == min_val)
        row, col = min_idx[0][0], min_idx[1][0]

        # 转换为经纬度
        lon, lat = rasterio.transform.rowcol(self.dem_transform, col, row, offset='ul')
        # 注意：rowcol 返回的是 pixel corner，需要调整

        # 使用正确的方法获取中心点坐标
        from rasterio.transform import xy
        lon, lat = xy(self.dem_transform, row, col)

        return {
            "lon": float(lon),
            "lat": float(lat),
            "elevation": float(min_val)
        }
