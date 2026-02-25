import * as Cesium from 'cesium'

export function useMeasure(viewer) {
  let activeMeasure = null
  let measurePoints = []
  let measureEntity = null
  let measurePointEntities = []
  let measureHandler = null
  let active = false

  const startMeasure = (type) => {
    if (active) {
      clearMeasure()
    }

    active = true
    activeMeasure = type
    measurePoints = []
    measurePointEntities = []

    measureHandler = new Cesium.ScreenSpaceEventHandler(viewer.scene.canvas)

    measureHandler.setInputAction((click) => {
      // 尝试使用pickPosition获取地面位置
      let cartesian = viewer.scene.pickPosition(click.position)

      // 如果没有击中地面，尝试pickEllipsoid
      if (!cartesian) {
        cartesian = viewer.camera.pickEllipsoid(click.position)
      }

      if (cartesian) {
        measurePoints.push(cartesian)

        // 添加测量点标记
        const pointEntity = viewer.entities.add({
          position: cartesian,
          point: {
            pixelSize: 5,
            color: Cesium.Color.YELLOW
          }
        })
        measurePointEntities.push(pointEntity)

        // 更新测量线
        updateMeasureLine()
      }
    }, Cesium.ScreenSpaceEventType.LEFT_CLICK)

    // 双击结束面积测量
    measureHandler.setInputAction((click) => {
      if (activeMeasure === 'area' && measurePoints.length >= 3) {
        finishAreaMeasure()
      }
    }, Cesium.ScreenSpaceEventType.LEFT_DOUBLE_CLICK)

    return measureHandler
  }

  const updateMeasureLine = () => {
    if (measurePoints.length < 2) return

    let distance = 0

    if (activeMeasure === 'distance') {
      // 计算总距离
      for (let i = 0; i < measurePoints.length - 1; i++) {
        distance += Cesium.Cartesian3.distance(measurePoints[i], measurePoints[i + 1])
      }

      // 显示距离
      if (measureEntity) {
        viewer.entities.remove(measureEntity)
      }

      // 创建折线
      measureEntity = viewer.entities.add({
        polyline: {
          positions: measurePoints,
          width: 3,
          material: Cesium.Color.YELLOW
        }
      })

      // 在最后一点显示距离
      const lastPoint = measurePoints[measurePoints.length - 1]
      const distanceLabel = viewer.entities.add({
        position: lastPoint,
        label: {
          text: `总距离: ${distance.toFixed(2)} 米`,
          font: '14px sans-serif',
          fillColor: Cesium.Color.YELLOW,
          showBackground: true,
          backgroundColor: new Cesium.Color(0, 0, 0, 0.7)
        }
      })
      measurePointEntities.push(distanceLabel)
    } else if (activeMeasure === 'area') {
      // 面积测量时显示多边形边框
      if (measurePoints.length >= 3) {
        if (measureEntity) {
          viewer.entities.remove(measureEntity)
        }
        measureEntity = viewer.entities.add({
          polygon: {
            hierarchy: measurePoints,
            material: Cesium.Color.YELLOW.withAlpha(0.2),
            outline: true,
            outlineColor: Cesium.Color.YELLOW
          }
        })
      } else {
        // 点数不足3个时显示折线
        if (measureEntity) {
          viewer.entities.remove(measureEntity)
        }
        measureEntity = viewer.entities.add({
          polyline: {
            positions: measurePoints,
            width: 2,
            material: Cesium.Color.YELLOW.withAlpha(0.5)
          }
        })
      }
    }
  }

  const clearMeasure = () => {
    measurePoints = []
    activeMeasure = null
    active = false

    if (measureEntity) {
      viewer.entities.remove(measureEntity)
      measureEntity = null
    }

    // 清除所有测量点标记
    measurePointEntities.forEach(entity => {
      viewer.entities.remove(entity)
    })
    measurePointEntities = []

    if (measureHandler) {
      measureHandler.destroy()
      measureHandler = null
    }
  }

  const measureArea = () => {
    if (measurePoints.length < 3) return 0

    // 使用球面多边形面积计算
    const positions = measurePoints.map(p => {
      const cartographic = Cesium.Cartographic.fromCartesian(p)
      return Cesium.Cartesian3.fromRadians(cartographic.longitude, cartographic.latitude)
    })

    // 闭合多边形
    positions.push(positions[0])

    // 计算面积（近似）
    let area = 0
    const n = measurePoints.length
    for (let i = 0; i < n; i++) {
      const j = (i + 1) % n
      const p1 = measurePoints[i]
      const p2 = measurePoints[j]

      const c1 = Cesium.Cartographic.fromCartesian(p1)
      const c2 = Cesium.Cartographic.fromCartesian(p2)

      // 简化的球面面积计算
      const lat1 = c1.latitude
      const lat2 = c2.latitude
      const lon1 = c1.longitude
      const lon2 = c2.longitude

      area += (lon2 - lon1) * (2 + Math.sin(lat1) + Math.sin(lat2))
    }

    area = Math.abs(area * 6371000 * 6371000 / 2)
    return area
  }

  const finishAreaMeasure = () => {
    if (measurePoints.length < 3) return

    const area = measureArea()

    if (measureEntity) {
      viewer.entities.remove(measureEntity)
    }

    measureEntity = viewer.entities.add({
      polygon: {
        hierarchy: measurePoints,
        material: Cesium.Color.YELLOW.withAlpha(0.3),
        outline: true,
        outlineColor: Cesium.Color.YELLOW
      }
    })

    // 显示面积
    const centerPoint = measurePoints[Math.floor(measurePoints.length / 2)]
    const areaLabel = viewer.entities.add({
      position: centerPoint,
      label: {
        text: `总面积: ${area.toFixed(2)} 平方米`,
        font: '14px sans-serif',
        fillColor: Cesium.Color.YELLOW,
        showBackground: true,
        backgroundColor: new Cesium.Color(0, 0, 0, 0.7)
      }
    })
    measurePointEntities.push(areaLabel)
  }

  return {
    startMeasure,
    clearMeasure,
    finishAreaMeasure,
    measureArea,
    getActiveMeasure: () => activeMeasure,
    getMeasurePoints: () => measurePoints
  }
}
