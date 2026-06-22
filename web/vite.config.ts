import { fileURLToPath, URL } from 'node:url' // 导入 Node 的 URL 工具，用来配置路径别名

import vue from '@vitejs/plugin-vue' // 导入 Vue 的 Vite 插件

import AutoImport from 'unplugin-auto-import/vite' // 导入自动导入插件，用来自动导入 Element Plus API

import Components from 'unplugin-vue-components/vite' // 导入组件自动注册插件，用来按需注册组件

import { ElementPlusResolver } from 'unplugin-vue-components/resolvers' // 导入 Element Plus 组件解析器

import { defineConfig } from 'vite' // 导入 Vite 配置函数

import vueDevTools from 'vite-plugin-vue-devtools' // 导入 Vue DevTools 插件

// https://vite.dev/config/ // 保留 Vite 官方配置文档链接
export default defineConfig({ // 导出 Vite 配置
  plugins: [ // 配置 Vite 插件列表
    vue(), // 启用 Vue 单文件组件支持
    vueDevTools(), // 启用 Vue DevTools 支持
    AutoImport({ // 启用自动导入能力
      resolvers: [ElementPlusResolver()], // 让 Element Plus 的函数和样式可以按需导入
    }), // 自动导入插件配置结束
    Components({ // 启用组件自动注册能力
      resolvers: [ElementPlusResolver()], // 让 Element Plus 组件可以按需导入
    }), // 组件自动注册插件配置结束
  ], // 插件列表结束
  resolve: { // 配置模块解析规则
    alias: { // 配置路径别名
      '@': fileURLToPath(new URL('./src', import.meta.url)), // 把 @ 指向 src 目录
    }, // 路径别名配置结束
  }, // 模块解析配置结束
  server: { // 配置本地开发服务器
    host: '127.0.0.1', // 明确监听 IPv4 回环地址，让 localhost 和 127.0.0.1 都可访问
    port: 5173, // 固定开发端口，保持项目访问地址稳定
  }, // 本地开发服务器配置结束
  test: { // 配置 Vitest 测试运行环境
    server: { // 配置测试服务器的依赖处理方式
      deps: { // 指定必须经过 Vite 转换的依赖
        inline: [/element-plus/], // Element Plus 会导入 CSS，不能交给原生 Node 直接加载
      }, // 测试依赖配置结束
    }, // 测试服务器配置结束
  }, // Vitest 配置结束
}) // Vite 配置结束
