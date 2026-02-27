from fastapi import APIRouter, UploadFile, File, HTTPException
from pathlib import Path
import json

# 使用共享的单例服务
from app.services import get_terrain_service

router = APIRouter()

@router.get("/boundary")
async def get_study_area_boundary():
    """获取研究区边界"""
    from app.config import settings
    boundary_path = Path(settings.data_dir) / "业州镇_boundary.geojson"
    if boundary_path.exists():
        with open(boundary_path, 'r') as f:
            return json.load(f)
    return {"status": "not_found", "message": "Boundary file not found"}

@router.post("/upload")
async def upload_dem(file: UploadFile = File(...)):
    """上传DEM数据"""
    if not file.filename.endswith('.tif') and not file.filename.endswith('.tiff'):
        raise HTTPException(status_code=400, detail="Only TIF files supported")

    terrain_service = get_terrain_service()
    data_dir = terrain_service.data_dir
    save_path = data_dir / file.filename
    with open(save_path, "wb") as f:
        content = await file.read()
        f.write(content)

    try:
        result = terrain_service.load_dem(str(save_path))
        return result
    except Exception as e:
        import traceback
        raise HTTPException(status_code=500, detail=f"Error loading DEM: {str(e)}\n{traceback.format_exc()}")

@router.get("/info")
async def get_terrain_info():
    """获取已加载地形信息"""
    terrain_service = get_terrain_service()
    if not terrain_service.dem_metadata:
        return {"status": "no_data", "message": "No DEM loaded"}
    return terrain_service.dem_metadata

@router.get("/point")
async def get_point_elevation(lon: float, lat: float):
    """获取指定点的高程"""
    terrain_service = get_terrain_service()
    try:
        elevation = terrain_service.get_elevation_at_point(lon, lat)
        if elevation is None:
            raise HTTPException(status_code=404, detail="Point outside DEM range")
        return {"lon": lon, "lat": lat, "elevation": elevation}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/lowest-point")
async def get_lowest_point():
    """获取DEM中的最低点位置（默认河道入口点）"""
    terrain_service = get_terrain_service()
    if terrain_service.current_dem is None:
        raise HTTPException(status_code=400, detail="DEM not loaded")

    try:
        lowest = terrain_service.get_lowest_point()
        return lowest
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
