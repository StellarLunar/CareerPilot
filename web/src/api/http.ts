import axios from 'axios' // 导入 axios，用来创建统一的 HTTP 请求实例

export const API_BASE_URL = 'http://127.0.0.1:8000' // 定义后端 FastAPI 的基础地址

export const http = axios.create({ // 创建一个统一的 axios 实例
  baseURL: API_BASE_URL, // 设置所有请求默认从 FastAPI 后端地址开始
  timeout: 30000, // 设置请求超时时间为 30 秒，AI 接口可能会比较慢
  headers: { // 设置默认请求头
    'Content-Type': 'application/json', // 告诉后端请求体默认是 JSON
  }, // 默认请求头配置结束
}) // axios 实例创建结束

http.interceptors.response.use( // 注册响应拦截器，用来统一处理成功和失败响应
  (response) => response, // 成功响应直接原样返回
  (error) => { // 失败响应进入这里统一处理
    const message = error.response?.data?.detail || error.message || '请求失败' // 优先读取 FastAPI 的 detail 错误信息
    return Promise.reject(new Error(message)) // 把错误转成标准 Error，方便页面显示
  }, // 失败响应处理结束
) // 响应拦截器注册结束