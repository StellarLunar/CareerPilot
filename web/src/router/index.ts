import { createRouter, createWebHistory } from 'vue-router'

import CleaningView from '@/views/CleaningView.vue'
import CrawlView from '@/views/CrawlView.vue'
import JobsWorkbenchView from '@/views/JobsWorkbenchView.vue'
import ResumeEditorView from '@/views/ResumeEditorView.vue'
import ResumesView from '@/views/ResumesView.vue'
import SettingsView from '@/views/SettingsView.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    { path: '/', name: 'jobs', component: JobsWorkbenchView },
    { path: '/resumes', name: 'resumes', component: ResumesView },
    { path: '/resumes/:resumeId/edit', name: 'resume-editor', component: ResumeEditorView, meta: { standalone: true } },
    { path: '/crawl', name: 'crawl', component: CrawlView },
    { path: '/cleaning', name: 'cleaning', component: CleaningView },
    { path: '/settings', name: 'settings', component: SettingsView },
  ],
})

export default router
