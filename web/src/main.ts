import { createApp } from 'vue' // 导入 Vue 创建应用的方法

import { createPinia } from 'pinia' // 导入 Pinia 状态管理

import App from './App.vue' // 导入根组件

import router from './router' // 导入路由配置

import './styles/tokens.css' // 导入 CareerPilot 设计变量

import './styles/base.css' // 导入全局基础样式

const app = createApp(App) // 创建 Vue 应用实例

app.use(createPinia()) // 注册 Pinia 状态管理

app.use(router) // 注册 Vue Router

app.mount('#app') // 把 Vue 应用挂载到 HTML 中的 #app 节点