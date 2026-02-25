import * as Cesium from 'cesium'
import { ref } from 'vue'

// 水深分级颜色配置
const DEPTH_LEVELS = [
  { min: 0, max: 1, color: Cesium.Color.fromCssColorString('#87CEEB'), label: '0-1m' },
  { min: 1, max: 3, color: Cesium.Color.fromCssColorString('#00BFFF'), label: '1-3m' },
  { min: 3, max: 5, color: Cesium.Color.fromCssColorString('#0000CD'), label: '3-5m' },
  { min: 5, max: Infinity, color: Cesium.Color.fromCssColorString('#000080'), label: '>5m' }
]

// 根据水深获取颜色
const getDepthColor = (depth) => {
  for (const level of DEPTH_LEVELS) {
    if (depth >= level.min && depth < level.max) {
      return level.color.withAlpha(0.5)
    }
  }
  return Cesium.Color.BLUE.withAlpha(0.4)
}

export function useCesium() {
  const viewer = ref(null)

  // 临时禁用自定义地形，使用默认 ellipsoid
  const createTerrainProvider = () => {
    // Cesium Ion 地形需要正确的 token 配置
    // 这里先返回 undefined 使用默认地形
    return undefined
  }

  const initViewer = (containerId) => {
    viewer.value = new Cesium.Viewer(containerId, {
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
    viewer.value.cesiumWidget.creditContainer.style.display = 'none'

    return viewer
  }

  const flyToRegion = (bounds) => {
    if (!viewer.value) return

    viewer.value.camera.flyTo({
      destination: Cesium.Rectangle.fromDegrees(
        bounds.west,
        bounds.south,
        bounds.east,
        bounds.north
      ),
      duration: 2
    })
  }

  const addFloodPolygon = (geojson, waterLevel, depthData = null, options = {}) => {
    if (!viewer.value) return null

    const { color = Cesium.Color.BLUE.withAlpha(0.4), height = waterLevel } = options

    // 如果有水深数据，使用分级颜色
    const useDepthColoring = depthData !== null

    const dataSource = Cesium.GeoJsonDataSource.load(geojson, {
      stroke: Cesium.Color.BLUE,
      strokeWidth: 2,
      fill: color,
      markerSize: 0
    })

    viewer.value.dataSources.add(dataSource).then(ds => {
      ds.entities.values.forEach((entity, index) => {
        if (entity.polygon) {
          // 如果有水深数据，根据深度设置颜色
          if (useDepthColoring && depthData && depthData[index] !== undefined) {
            const depth = waterLevel - depthData[index]
            entity.polygon.material = getDepthColor(depth)
          } else {
            entity.polygon.material = color
          }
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
    if (!viewer.value) return

    // 保留第一个dataSource（基础底图），删除其他
    for (let i = viewer.value.dataSources.length - 1; i >= 0; i--) {
      viewer.value.dataSources.remove(viewer.value.dataSources.get(i))
    }
  }

  const setBaseLayer = (layerType) => {
    if (!viewer.value) return

    // 切换底图
    const imageryLayers = viewer.value.imageryLayers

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

  // 点击添加入口点功能
  let clickHandler = null

  const enableClickToAddEntryPoint = (callback) => {
    if (!viewer.value) return null

    clickHandler = new Cesium.ScreenSpaceEventHandler(viewer.value.scene.canvas)

    clickHandler.setInputAction(function(click) {
      // 尝试使用pickPosition获取地面位置
      let cartesian = viewer.value.scene.pickPosition(click.position)

      // 如果没有击中地面，尝试pickEllipsoid
      if (!cartesian) {
        cartesian = viewer.value.camera.pickEllipsoid(click.position)
      }

      if (cartesian) {
        const cartographic = Cesium.Cartographic.fromCartesian(cartesian)
        const lon = Cesium.Math.toDegrees(cartographic.longitude)
        const lat = Cesium.Math.toDegrees(cartographic.latitude)

        // 添加标记点
        const entity = viewer.value.entities.add({
          position: cartesian,
          point: {
            pixelSize: 10,
            color: Cesium.Color.RED,
            outlineColor: Cesium.Color.WHITE,
            outlineWidth: 2
          },
          label: {
            text: `(${lon.toFixed(4)}, ${lat.toFixed(4)})`,
            font: '12px sans-serif',
            fillColor: Cesium.Color.BLACK,
            showBackground: true,
            backgroundColor: new Cesium.Color(1, 1, 1, 0.7)
          }
        })

        // 回调
        if (callback) {
          callback({ lon, lat, entity })
        }
      }
    }, Cesium.ScreenSpaceEventType.LEFT_CLICK)

    return clickHandler
  }

  const disableClickToAddEntryPoint = (handler) => {
    if (handler) {
      handler.destroy()
      handler = null
    }
  }

  return {
    viewer,
    initViewer,
    flyToRegion,
    addFloodPolygon,
    clearFloodData,
    setBaseLayer,
    enableClickToAddEntryPoint,
    disableClickToAddEntryPoint
  }
}
