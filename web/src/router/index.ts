import { createRouter, createWebHistory } from 'vue-router' // 导入 Vue Router 的创建函数和 history 模式

import CrawlView from '@/views/CrawlView.vue' // 导入数据抓取页面
import JobsWorkbenchView from '@/views/JobsWorkbenchView.vue' // 导入岗位工作台页面
import ResumeEditorView from '@/views/ResumeEditorView.vue' // 导入简历定制编辑页面
import ResumesView from '@/views/ResumesView.vue' // 导入简历库页面
import SettingsView from '@/views/SettingsView.vue' // 导入设置页面

const router = createRouter({ // 创建路由实例
  history: createWebHistory(import.meta.env.BASE_URL), // 使用浏览器 history 模式
  routes: [ // 定义路由列表
    { // 岗位工作台路由
      path: '/', // 路由路径
      name: 'jobs', // 路由名称
      component: JobsWorkbenchView, // 对应岗位工作台组件
    }, // 岗位工作台路由结束
    { // 简历库路由
      path: '/resumes', // 路由路径
      name: 'resumes', // 路由名称
      component: ResumesView, // 对应简历库组件
    }, // 简历库路由结束
    { // 简历定制编辑路由
      path: '/resumes/:resumeId/edit', // 路由路径，使用 resumeId 定位要编辑的简历
      name: 'resume-editor', // 路由名称
      component: ResumeEditorView, // 对应简历定制编辑组件
      meta: { standalone: true }, // 使用独立布局，避免左侧菜单挤占编辑空间
    }, // 简历定制编辑路由结束
    { // 数据抓取路由
      path: '/crawl', // 路由路径
      name: 'crawl', // 路由名称
      component: CrawlView, // 对应数据抓取组件
    }, // 数据抓取路由结束
    { // 设置路由
      path: '/settings', // 路由路径
      name: 'settings', // 路由名称
      component: SettingsView, // 对应设置组件
    }, // 设置路由结束
  ], // 路由列表结束
}) // 路由实例创建结束

export default router // 导出路由实例
