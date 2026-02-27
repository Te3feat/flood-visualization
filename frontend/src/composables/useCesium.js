import * as Cesium from 'cesium'
import { ref } from 'vue'
import axios from 'axios'

// 设置 Cesium Ion token
Cesium.Ion.defaultAccessToken = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJqdGkiOiI2NzA0MDYzYy01YTVmLTQ2ZjktYWFjMS02MDJjMzk5NmNiZDkiLCJpZCI6MzU0MTQ1LCJpYXQiOjE3NzExNjYyOTN9.I-0RfnfEhsbZ9Zf6zCJ8JYstNgeKx7ruqWhCXUc0oWA'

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

  // 加载并显示研究区边界
  let studyAreaDataSource = null

  const loadStudyAreaBoundary = async () => {
    if (!viewer.value) return

    try {
      const response = await axios.get('/api/terrain/boundary')
      const geojson = response.data

      if (geojson && geojson.features && geojson.features.length > 0) {
        // 使用GeoJsonDataSource加载边界
        studyAreaDataSource = await Cesium.GeoJsonDataSource.load(geojson, {
          stroke: Cesium.Color.RED,
          strokeWidth: 3,
          fill: Cesium.Color.TRANSPARENT,
          markerSize: 0
        })

        // 给dataSource设置名称，用于区分
        studyAreaDataSource.name = 'studyArea'

        viewer.value.dataSources.add(studyAreaDataSource)

        // 设置边界样式
        studyAreaDataSource.entities.values.forEach(entity => {
          if (entity.polygon) {
            entity.polygon.outline = true
            entity.polygon.outlineColor = Cesium.Color.RED
            entity.polygon.outlineWidth = 3
            entity.polygon.fill = false
          }
          if (entity.polyline) {
            entity.polyline.width = 3
            entity.polyline.material = Cesium.Color.RED
          }
        })

        console.log('研究区边界已加载')
      }
    } catch (error) {
      console.warn('加载研究区边界失败:', error.message)
    }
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
          // 贴合地形，不设置固定高度
          entity.polygon.heightReference = Cesium.HeightReference.CLAMP_TO_GROUND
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

    // 删除除边界线以外的所有dataSource
    for (let i = viewer.value.dataSources.length - 1; i >= 0; i--) {
      const ds = viewer.value.dataSources.get(i)
      // 保留研究区边界
      if (ds.name === 'studyArea') {
        continue
      }
      viewer.value.dataSources.remove(ds)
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
  let currentEntryPointEntity = null
  let currentLabelEntity = null

  const enableClickToAddEntryPoint = (callback) => {
    if (!viewer.value) {
      console.warn('Viewer not initialized')
      return null
    }

    console.log('Enabling click to add entry point')
    clickHandler = new Cesium.ScreenSpaceEventHandler(viewer.value.scene.canvas)

    clickHandler.setInputAction(async function(click) {
      console.log('Click detected at:', click.position)
      // 使用pickEllipsoid获取球面位置
      const cartesian = viewer.value.camera.pickEllipsoid(click.position)
      console.log('Cartesian:', cartesian)

      if (cartesian) {
        const cartographic = Cesium.Cartographic.fromCartesian(cartesian)
        const lon = Cesium.Math.toDegrees(cartographic.longitude)
        const lat = Cesium.Math.toDegrees(cartographic.latitude)

        // 先清除之前的入口点标记
        if (currentEntryPointEntity) {
          viewer.value.entities.remove(currentEntryPointEntity)
          currentEntryPointEntity = null
        }
        if (currentLabelEntity) {
          viewer.value.entities.remove(currentLabelEntity)
          currentLabelEntity = null
        }

        // 获取该点的高程
        let elevation = null
        try {
          const response = await axios.get('/api/terrain/point', {
            params: { lon, lat }
          })
          elevation = response.data.elevation
        } catch (error) {
          console.warn('获取高程失败:', error.message)
        }

        // 添加标记点，显示坐标和高程
        console.log('Adding entity, elevation:', elevation)
        const labelText = elevation !== null
          ? `高程: ${elevation.toFixed(1)}m`
          : `(${lon.toFixed(4)}, ${lat.toFixed(4)})`

        // 使用简单的圆形billboard
        const canvas = document.createElement('canvas')
        canvas.width = 32
        canvas.height = 32
        const ctx = canvas.getContext('2d')
        ctx.beginPath()
        ctx.arc(16, 16, 14, 0, 2 * Math.PI)
        ctx.fillStyle = 'red'
        ctx.fill()
        ctx.strokeStyle = 'white'
        ctx.lineWidth = 2
        ctx.stroke()
        const imageUrl = canvas.toDataURL()

        const entity = viewer.value.entities.add({
          position: cartesian,
          billboard: {
            image: imageUrl,
            width: 32,
            height: 32,
            verticalOrigin: Cesium.VerticalOrigin.CENTER,
            disableDepthTestDistance: Number.POSITIVE_INFINITY
          }
        })
        console.log('Entity added:', entity)

        // 添加label（禁用深度测试，确保始终显示在最前面）
        const labelEntity = viewer.value.entities.add({
          position: cartesian,
          label: {
            text: labelText,
            font: '14px sans-serif',
            fillColor: Cesium.Color.BLACK,
            showBackground: true,
            backgroundColor: new Cesium.Color(1, 1, 1, 0.8),
            verticalOrigin: Cesium.VerticalOrigin.BOTTOM,
            pixelOffset: new Cesium.Cartesian2(0, -20),
            disableDepthTestDistance: Number.POSITIVE_INFINITY
          }
        })
        console.log('Label entity added:', labelEntity)

        // 保存当前entity引用
        currentEntryPointEntity = entity
        currentLabelEntity = labelEntity

        // 确保实体可见
        entity.show = true
        labelEntity.show = true

        console.log('All entities added and should be visible')

        // 回调
        if (callback) {
          callback({ lon, lat, elevation, entity })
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
    // 清除入口点标记
    if (currentEntryPointEntity && viewer.value) {
      viewer.value.entities.remove(currentEntryPointEntity)
      currentEntryPointEntity = null
    }
    if (currentLabelEntity && viewer.value) {
      viewer.value.entities.remove(currentLabelEntity)
      currentLabelEntity = null
    }
  }

  return {
    viewer,
    initViewer,
    flyToRegion,
    loadStudyAreaBoundary,
    addFloodPolygon,
    clearFloodData,
    setBaseLayer,
    enableClickToAddEntryPoint,
    disableClickToAddEntryPoint
  }
}
