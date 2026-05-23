App({
  globalData: {
    serverUrl: 'http://localhost:5000',
    userInfo: null,
  },

  onLaunch() {
    // 小程序启动自动检查服务端连通性
    this.checkServer()
  },

  checkServer() {
    wx.request({
      url: this.globalData.serverUrl + '/api/health',
      success: () => {
        console.log('[Server] ✅ 服务端在线')
      },
      fail: () => {
        wx.showToast({ title: '⚠️ 服务端连接失败', icon: 'none' })
      }
    })
  }
})
