# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Flood visualization system with a Python FastAPI backend and Vue 3 + Cesium frontend. The system performs flood simulation analysis on DEM (Digital Elevation Model) data and visualizes results on an interactive 3D map.

## Common Commands

### Backend (Python/FastAPI)

```bash
cd backend
source venv/bin/activate  # Activate virtual environment
python main.py             # Run backend server on port 8000
uvicorn main:app --reload  # Auto-reload development server

# Run tests
pytest
pytest tests/test_flood_algorithms.py -v
```

### Frontend (Vue/Vite)

```bash
cd frontend
npm install              # Install dependencies
npm run dev              # Dev server on port 3000
npm run build            # Production build
```

## Architecture

### Backend Structure (`backend/app/`)

- **`api/`** - FastAPI route handlers
  - `terrain.py` - DEM upload, terrain info, elevation queries
  - `flood.py` - Flood calculation endpoints (unconfined, confined, optimized algorithms)

- **`services/`** - Core business logic (singleton pattern)
  - `terrain_service.py` - DEM loading, raster processing, elevation queries using rasterio
  - `flood_service.py` - Three flood algorithms: unconfined (simple threshold), confined (entry-point based), optimized (improved algorithm)

- **`tools/`** - Utility tools (e.g., `fill_dem_sinks.py` for DEM preprocessing)
- **`utils/`** - Helper functions (e.g., `fill_sinks.py`)

- **`config.py`** - Settings via pydantic-settings, reads from `.env`
- **`data_dir`** - Default: `data/` directory in project root

### Frontend Structure (`frontend/src/`)

- **`App.vue`** - Main component, orchestrates ControlPanel and Cesium viewer
- **`composables/`** - Vue composition API utilities
  - `useCesium.js` - Cesium viewer initialization, flood polygon rendering, entry point marking, base layer switching
  - `useMeasure.js` - Distance/area measurement tools

- **`components/`**
  - `ControlPanel.vue` - Sidebar with DEM upload, water level input, algorithm selection, calculation controls
  - `Legend.vue` - Flood depth legend display

- **`services/storageService.js`** - LocalStorage for saving flood results and view states

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/terrain/upload` | Upload DEM (.tif) |
| GET | `/api/terrain/info` | Get loaded terrain metadata |
| GET | `/api/terrain/point?lon=&lat=` | Get elevation at point |
| GET | `/api/terrain/lowest-point` | Get lowest point (default entry) |
| POST | `/api/flood/unconfined` | Unconfined flood calculation |
| POST | `/api/flood/confined` | Confined flood with entry points |
| POST | `/api/flood/optimized` | Optimized algorithm |
| POST | `/api/flood/compare` | Compare all methods |
| GET | `/api/health` | Health check |

## Key Technical Details

- **Flood Algorithms**: All return GeoJSON polygons with computation time, flooded area (m²), and cell count
- **Cesium Integration**: Uses `vite-plugin-cesium` with Ion token configured in `vite.config.js`
- **Service Singleton**: `TerrainService` and `FloodService` use global singleton pattern via `app/services/__init__.py`
- **CORS**: Enabled for all origins in backend
- **DEM Format**: Rasterio-compatible GeoTIFF

## Development Notes

- Backend uses Python 3.9+ with virtual environment in `backend/venv/`
- Frontend proxies `/api` requests to `http://localhost:8000` (configured in vite.config.js)
- Default view region: Jianshi County, Hubei Province (中国湖北省建始县)
- Entry points are stored in localStorage and can be clicked on the map to add
