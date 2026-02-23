from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional, Dict, Any

# 使用共享的单例服务
from app.services import get_terrain_service, get_flood_service

router = APIRouter()

# 请求模型
class FloodRequest(BaseModel):
    water_level: float
    method: str = "unconfined"
    entry_points: Optional[List[Dict[str, float]]] = None

class CompareRequest(BaseModel):
    water_levels: List[float]
    entry_points: Optional[List[Dict[str, float]]] = None

# 改进算法也支持单个水位值
class OptimizedRequest(BaseModel):
    water_level: float
    entry_points: Optional[List[Dict[str, float]]] = None

# 响应模型
class FloodResponse(BaseModel):
    success: bool
    method: str
    water_level: float
    flooded_area: float
    flooded_cells: int
    computation_time: float
    result_geojson: Dict[str, Any]

@router.post("/unconfined")
async def calculate_unconfined(request: FloodRequest):
    """无源淹没计算"""
    terrain_service = get_terrain_service()
    flood_service = get_flood_service()

    if terrain_service.current_dem is None:
        raise HTTPException(status_code=400, detail="DEM not loaded")

    result = flood_service.unconfined_flood(request.water_level)
    return FloodResponse(
        success=True,
        method=result.method,
        water_level=result.water_level,
        flooded_area=result.flooded_area,
        flooded_cells=result.flooded_cells,
        computation_time=result.computation_time,
        result_geojson=result.result_geojson
    )

@router.post("/confined")
async def calculate_confined(request: FloodRequest):
    """有源淹没计算"""
    terrain_service = get_terrain_service()
    flood_service = get_flood_service()

    if terrain_service.current_dem is None:
        raise HTTPException(status_code=400, detail="DEM not loaded")

    if not request.entry_points:
        raise HTTPException(status_code=400, detail="Entry points required for confined flood")

    result = flood_service.confined_flood(request.water_level, request.entry_points)
    return FloodResponse(
        success=True,
        method=result.method,
        water_level=result.water_level,
        flooded_area=result.flooded_area,
        flooded_cells=result.flooded_cells,
        computation_time=result.computation_time,
        result_geojson=result.result_geojson
    )

@router.post("/optimized")
async def calculate_optimized(request: OptimizedRequest):
    """改进算法计算"""
    terrain_service = get_terrain_service()
    flood_service = get_flood_service()

    if terrain_service.current_dem is None:
        raise HTTPException(status_code=400, detail="DEM not loaded")

    if not request.entry_points:
        raise HTTPException(status_code=400, detail="Entry points required for optimized flood")

    results = flood_service.optimized_flood([request.water_level], request.entry_points)

    if results:
        r = results[0]
        return {
            "success": True,
            "method": "optimized",
            "water_level": r.water_level,
            "flooded_area": r.flooded_area,
            "flooded_cells": r.flooded_cells,
            "computation_time": r.computation_time,
            "result_geojson": r.result_geojson
        }
    return {"success": False, "detail": "No results"}

@router.post("/compare")
async def compare_methods(request: CompareRequest):
    """对比分析三种算法"""
    terrain_service = get_terrain_service()
    flood_service = get_flood_service()

    if terrain_service.current_dem is None:
        raise HTTPException(status_code=400, detail="DEM not loaded")

    results = {
        "water_levels": request.water_levels,
        "methods": []
    }

    for level in request.water_levels:
        level_result = {
            "water_level": level,
            "unconfined": None,
            "confined": None,
            "optimized": None
        }

        # 无源淹没
        unconfined_result = flood_service.unconfined_flood(level)
        level_result["unconfined"] = {
            "flooded_area": unconfined_result.flooded_area,
            "flooded_cells": unconfined_result.flooded_cells,
            "computation_time": unconfined_result.computation_time
        }

        # 有源淹没（如果有入口点）
        if request.entry_points:
            try:
                confined_result = flood_service.confined_flood(level, request.entry_points)
                level_result["confined"] = {
                    "flooded_area": confined_result.flooded_area,
                    "flooded_cells": confined_result.flooded_cells,
                    "computation_time": confined_result.computation_time
                }

                # 改进算法
                optimized_results = flood_service.optimized_flood([level], request.entry_points)
                if optimized_results:
                    level_result["optimized"] = {
                        "flooded_area": optimized_results[0].flooded_area,
                        "flooded_cells": optimized_results[0].flooded_cells,
                        "computation_time": optimized_results[0].computation_time
                    }
            except Exception as e:
                level_result["error"] = str(e)

        results["methods"].append(level_result)

    return results
