#!/usr/bin/env python3
"""
DEM填洼工具（增强版）
用法:
  python -m app.tools.fill_dem_sinks <input_dem> <output_dem> [--iterations N] [--weight W]
  python -m app.tools.fill_dem_sinks data/yezhou.tif data/yezhou_filled.tif

选项:
  --iterations N   最大迭代次数（默认100）
  --weight W      平坦区权重（默认0.01）
  --verbose       显示详细输出
"""
import sys
import rasterio
import numpy as np
from pathlib import Path
from app.utils.fill_sinks import fill_sinks_enhanced, fill_sinks_with_outlets


def main():
    args = sys.argv[1:]

    if len(args) < 2:
        print(__doc__)
        sys.exit(1)

    input_path = args[0]
    output_path = args[1]

    # 解析选项
    max_iterations = 100
    flat_area_weight = 0.01
    verbose = False

    i = 2
    while i < len(args):
        if args[i] == '--iterations' and i + 1 < len(args):
            max_iterations = int(args[i + 1])
            i += 2
        elif args[i] == '--weight' and i + 1 < len(args):
            flat_area_weight = float(args[i + 1])
            i += 2
        elif args[i] == '--verbose':
            verbose = True
            i += 1
        else:
            i += 1

    print(f"读取DEM: {input_path}")
    print(f"参数: iterations={max_iterations}, weight={flat_area_weight}")

    with rasterio.open(input_path) as src:
        dem = src.read(1)
        original_nodata = src.nodata

        # 处理nodata值（将原始nodata转为NaN处理）
        if original_nodata is not None:
            dem = np.where(dem == original_nodata, np.nan, dem)

        original_min = np.nanmin(dem)
        original_max = np.nanmax(dem)
        print(f"原始DEM高程范围: {original_min:.2f} - {original_max:.2f}")

        # 填洼处理（增强版）
        print("正在填洼处理（增强版）...")
        filled_dem = fill_sinks_enhanced(dem, max_iterations=max_iterations, flat_area_weight=flat_area_weight)

        # 将NaN转回原始nodata值
        if original_nodata is not None:
            filled_dem = np.where(np.isnan(filled_dem), original_nodata, filled_dem)
        else:
            filled_dem = np.where(np.isnan(filled_dem), -9999, filled_dem)
            original_nodata = -9999

        # 计算填洼变化统计
        valid_mask = ~np.isnan(filled_dem) & (filled_dem != original_nodata)
        filled_min = np.nanmin(filled_dem[valid_mask]) if np.any(valid_mask) else 0
        filled_max = np.max(filled_dem[valid_mask])

        # 统计被填充的像元
        original_valid = dem != original_nodata
        diff = filled_dem - dem
        filled_cells = np.sum((diff > 0.01) & original_valid)
        avg_fill = np.mean(diff[(diff > 0.01) & original_valid]) if filled_cells > 0 else 0

        print(f"填洼后高程范围: {filled_min:.2f} - {filled_max:.2f}")
        print(f"填充像元数: {filled_cells}")
        print(f"平均填充高度: {avg_fill:.4f} 米")

        # 保存结果（保持原始nodata值）
        output_meta = src.meta.copy()
        output_meta.update({
            'dtype': rasterio.float32,
            'nodata': original_nodata
        })

        Path(output_path).parent.mkdir(parents=True, exist_ok=True)

        with rasterio.open(output_path, 'w', **output_meta) as dst:
            dst.write(filled_dem.astype(rasterio.float32), 1)

        print(f"已保存填洼后的DEM: {output_path}")


if __name__ == "__main__":
    main()
