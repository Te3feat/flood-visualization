import * as Cesium from 'cesium'

export function useCesium() {
  let viewer = null

  // 临时禁用自定义地形，使用默认 ellipsoid
  const createTerrainProvider = () => {
    // Cesium Ion 地形需要正确的 token 配置
    // 这里先返回 undefined 使用默认地形
    return undefined
  }

  const initViewer = (containerId) => {
    viewer = new Cesium.Viewer(containerId, {
      terrainProvider: createTerrainProvider(),
      baseLayerPicker: true,
      timeline: false,
      animation: false,
      homeButton: true,
      sceneModePicker: true,
      navigationHelpButton: false,
      infoBox: false,
      selectionIndicator: false,
      geocoder: false
    })

    // 隐藏默认版权信息
    viewer.cesiumWidget.creditContainer.style.display = 'none'

    return viewer
  }

  const flyToRegion = (bounds) => {
    if (!viewer) return

    viewer.camera.flyTo({
      destination: Cesium.Rectangle.fromDegrees(
        bounds.west,
        bounds.south,
        bounds.east,
        bounds.north
      ),
      duration: 2
    })
  }

  const addFloodPolygon = (geojson, waterLevel, options = {}) => {
    if (!viewer) return null

    const { color = Cesium.Color.BLUE.withAlpha(0.4), height = waterLevel } = options

    const dataSource = Cesium.GeoJsonDataSource.load(geojson, {
      stroke: Cesium.Color.BLUE,
      strokeWidth: 2,
      fill: color,
      markerSize: 0
    })

    viewer.dataSources.add(dataSource).then(ds => {
      ds.entities.values.forEach(entity => {
        if (entity.polygon) {
          entity.polygon.material = color
          entity.polygon.outline = true
          entity.polygon.outlineColor = Cesium.Color.BLUE
          entity.polygon.height = height
          entity.polygon.extrudedHeight = height + 10
        }
        if (entity.point) {
          entity.point.pixelSize = 5
          entity.point.color = Cesium.Color.RED
        }
      })
    })

    return dataSource
  }

  const clearFloodData = () => {
    if (!viewer) return

    // 保留第一个dataSource（基础底图），删除其他
    for (let i = viewer.dataSources.length - 1; i >= 0; i--) {
      viewer.dataSources.remove(viewer.dataSources.get(i))
    }
  }

  const setBaseLayer = (layerType) => {
    if (!viewer) return

    // 切换底图
    const imageryLayers = viewer.imageryLayers

    switch (layerType) {
      case 'satellite':
        // 卫星影像
        imageryLayers.removeAll()
        imageryLayers.addImageryProvider(
          new Cesium.IonImageryProvider({ assetId: 2 })
        )
        break
      case 'street':
        // 街道图
        imageryLayers.removeAll()
        imageryLayers.addImageryProvider(
          new Cesium.IonImageryProvider({ assetId: 3954 })
        )
        break
      case 'terrain':
        // 地形图
        imageryLayers.removeAll()
        imageryLayers.addImageryProvider(
          new Cesium.IonImageryProvider({ assetId: 3954 })
        )
        break
    }
  }

  return {
    viewer,
    initViewer,
    flyToRegion,
    addFloodPolygon,
    clearFloodData,
    setBaseLayer
  }
}
