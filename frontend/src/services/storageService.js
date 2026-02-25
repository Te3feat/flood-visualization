// 存储服务 - 使用浏览器localStorage实现数据持久化
const STORAGE_KEYS = {
  ENTRY_POINTS: 'flood_entry_points',
  FLOOD_HISTORY: 'flood_history',
  VIEW_STATES: 'flood_view_states'
}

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
  static getFloodHistory(limit = 100) {
    const data = localStorage.getItem(STORAGE_KEYS.FLOOD_HISTORY)
    const history = data ? JSON.parse(data) : []
    return history.slice(0, limit)
  }

  static saveFloodResult(result) {
    const history = this.getFloodHistory()
    result.id = Date.now()
    result.created_at = new Date().toISOString()
    history.unshift(result)
    localStorage.setItem(STORAGE_KEYS.FLOOD_HISTORY, JSON.stringify(history))
  }

  static deleteFloodResult(id) {
    const history = this.getFloodHistory().filter(r => r.id !== id)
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
