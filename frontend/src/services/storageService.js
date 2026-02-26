// 存储服务 - 使用浏览器localStorage实现数据持久化
const STORAGE_KEYS = {
  ENTRY_POINTS: 'flood_entry_points',
  FLOOD_HISTORY: 'flood_history',
  VIEW_STATES: 'flood_view_states'
}

// 限制历史记录最大数量，避免超出localStorage的5MB限制
const MAX_HISTORY_COUNT = 10

class StorageService {
  // 入口点管理
  static getEntryPoints() {
    const data = localStorage.getItem(STORAGE_KEYS.ENTRY_POINTS)
    return data ? JSON.parse(data) : []
  }

  static addEntryPoint(point) {
    const points = this.getEntryPoints()
    point.id = Date.now()
    point.created_at = new Date().toISOString()
    points.push(point)
    localStorage.setItem(STORAGE_KEYS.ENTRY_POINTS, JSON.stringify(points))
    return point.id
  }

  static deleteEntryPoint(id) {
    const points = this.getEntryPoints().filter(p => p.id !== id)
    localStorage.setItem(STORAGE_KEYS.ENTRY_POINTS, JSON.stringify(points))
  }

  // 历史记录管理
  static getFloodHistory(limit = MAX_HISTORY_COUNT) {
    const data = localStorage.getItem(STORAGE_KEYS.FLOOD_HISTORY)
    const history = data ? JSON.parse(data) : []
    return history.slice(0, limit)
  }

  static saveFloodResult(result) {
    // 只保存元数据，不保存完整的GeoJSON（节省存储空间）
    const summary = {
      id: Date.now(),
      created_at: new Date().toISOString(),
      method: result.method,
      water_level: result.water_level,
      flooded_area: result.flooded_area,
      flooded_cells: result.flooded_cells,
      computation_time: result.computation_time,
      // 不保存result_geojson以节省空间
    }

    const history = this.getFloodHistory(MAX_HISTORY_COUNT)
    history.unshift(summary)

    // 限制历史记录数量
    const trimmedHistory = history.slice(0, MAX_HISTORY_COUNT)
    localStorage.setItem(STORAGE_KEYS.FLOOD_HISTORY, JSON.stringify(trimmedHistory))
  }

  static deleteFloodResult(id) {
    const history = this.getFloodHistory(MAX_HISTORY_COUNT).filter(r => r.id !== id)
    localStorage.setItem(STORAGE_KEYS.FLOOD_HISTORY, JSON.stringify(history))
  }

  // 视图状态管理
  static getViewStates() {
    const data = localStorage.getItem(STORAGE_KEYS.VIEW_STATES)
    return data ? JSON.parse(data) : []
  }

  static saveViewState(state) {
    const states = this.getViewStates()
    const existing = states.findIndex(s => s.name === state.name)
    state.updated_at = new Date().toISOString()
    if (existing >= 0) {
      states[existing] = state
    } else {
      state.id = Date.now()
      state.created_at = state.updated_at
      states.push(state)
    }
    localStorage.setItem(STORAGE_KEYS.VIEW_STATES, JSON.stringify(states))
  }

  static loadViewState(name) {
    const states = this.getViewStates()
    return states.find(s => s.name === name)
  }

  static deleteViewState(name) {
    const states = this.getViewStates().filter(s => s.name !== name)
    localStorage.setItem(STORAGE_KEYS.VIEW_STATES, JSON.stringify(states))
  }
}

export default StorageService
