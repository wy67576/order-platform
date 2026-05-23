const BASE_URL = getApp().globalData.serverUrl

function request(path, options = {}) {
  return new Promise((resolve, reject) => {
    wx.request({
      url: BASE_URL + path,
      method: options.method || 'GET',
      data: options.data || {},
      header: { 'Content-Type': 'application/json' },
      success: res => {
        if (res.statusCode >= 400) {
          reject(new Error(res.data?.error || res.data?.detail || `请求失败(${res.statusCode})`))
        } else {
          resolve(res.data)
        }
      },
      fail: err => reject(new Error('网络错误：' + err.errMsg)),
    })
  })
}

// ===== 健康检查 =====
export const health = () => request('/api/health')

// ===== 订单 =====
export const submitOrder = (data) => request('/api/weapp/order', {
  method: 'POST',
  data,
})

export const getOrders = (contact) => request(`/api/weapp/orders?contact=${encodeURIComponent(contact)}`)

export const getOrderStatus = (orderId) => request(`/api/pipeline/status/${orderId}`)

// ===== 报价 =====
export const getQuote = (description, type) => request('/api/weapp/quote', {
  method: 'POST',
  data: { description, type },
})

// ===== 管理 =====
export const getAdminOrders = () => request('/api/orders')

export const triggerPipeline = (orderId) => request(`/api/pipeline/trigger/${orderId}`, {
  method: 'POST',
})

// ===== 输出 =====
export const getOutputFiles = (orderId) => request(`/output/${orderId}/`)
