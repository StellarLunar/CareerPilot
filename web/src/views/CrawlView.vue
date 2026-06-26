<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { createCareerType, listCareerTypes } from '@/api/cleaning'
import type { CareerType } from '@/api/cleaning'
import {
  createCrawlTask, getCookieStatus, getCrawlTask, listCrawlTaskLogs, listCrawlTaskResults,
  listCrawlTasks, pauseCrawlTask, resumeCrawlTask, saveCookie, stopCrawlTask, validateCurrentCookie,
} from '@/api/crawl'
import type { CookieStatus, CrawlResult, CrawlTask, CrawlTaskLog } from '@/api/crawl'

const loading=ref(false), cookieSaving=ref(false), typeDialog=ref(false)
const cookieText=ref(''), cookieStatus=ref<CookieStatus|null>(null)
const careerTypes=ref<CareerType[]>([]), tasks=ref<CrawlTask[]>([]), selectedTask=ref<CrawlTask|null>(null)
const logs=ref<CrawlTaskLog[]>([]), results=ref<CrawlResult[]>([])
const form=reactive({career_type_id:undefined as number|undefined,keyword:'Java 开发',city:'深圳',limit:10,risk_acknowledged:false})
const typeForm=reactive({name:'',description:''})
let timer:number|undefined
const activeStatuses=new Set(['pending','running','pausing','paused','stopping'])
const taskActive=computed(()=>Boolean(selectedTask.value&&activeStatuses.has(selectedTask.value.status)))
const canStart=computed(()=>Boolean(form.career_type_id&&cookieStatus.value?.ready&&form.risk_acknowledged&&!taskActive.value))
const progress=computed(()=>selectedTask.value?Math.min(100,Math.round(selectedTask.value.processed_count/Math.max(1,selectedTask.value.limit)*100)):0)

onMounted(async()=>{await loadAll();timer=window.setInterval(()=>void poll(),1200)})
onBeforeUnmount(()=>window.clearInterval(timer))

async function loadAll(){
  loading.value=true
  try{
    const [cookie,types,taskData]=await Promise.all([getCookieStatus(),listCareerTypes(),listCrawlTasks(30)])
    cookieStatus.value=cookie;careerTypes.value=types.items;tasks.value=taskData.items
    form.career_type_id ||= careerTypes.value[0]?.id
    if(tasks.value[0]) await selectTask(tasks.value[0])
  }catch(error){ElMessage.error(error instanceof Error?error.message:'页面加载失败')}finally{loading.value=false}
}
async function addCareerType(){
  if(!typeForm.name.trim()) return ElMessage.warning('请输入职业类型名称')
  try{const item=await createCareerType(typeForm);careerTypes.value.unshift(item);form.career_type_id=item.id;typeDialog.value=false;typeForm.name='';typeForm.description='';ElMessage.success('职业类型已创建')}
  catch(error){ElMessage.error(error instanceof Error?error.message:'职业类型创建失败')}
}
async function handleCookie(){
  if(!cookieText.value.trim()) return ElMessage.warning('请先粘贴 Cookie')
  cookieSaving.value=true
  try{const result=await saveCookie(cookieText.value);cookieStatus.value=await getCookieStatus();if(result.validation_status==='valid'){cookieText.value='';ElMessage.success('Cookie已验证并保存')}else ElMessage.warning(result.validation_message||'Cookie未通过验证')}
  catch(error){ElMessage.error(error instanceof Error?error.message:'Cookie保存失败')}finally{cookieSaving.value=false}
}
async function revalidateCookie(){try{const result=await validateCurrentCookie();cookieStatus.value=await getCookieStatus();ElMessage[result.validation_status==='valid'?'success':'warning'](result.validation_message||'验证完成')}catch(error){ElMessage.error(error instanceof Error?error.message:'Cookie验证失败')}}
async function start(){
  if(!form.career_type_id) return ElMessage.warning('请先选择职业类型')
  if(!canStart.value) return ElMessage.warning('请完成职业类型、Cookie和低频抓取确认')
  loading.value=true
  try{const task=await createCrawlTask({...form,career_type_id:form.career_type_id});tasks.value.unshift(task);await selectTask(task);ElMessage.success('抓取任务已启动')}
  catch(error){ElMessage.error(error instanceof Error?error.message:'抓取任务创建失败')}finally{loading.value=false}
}
async function selectTask(task:CrawlTask){selectedTask.value=task;const [detail,logData,resultData]=await Promise.all([getCrawlTask(task.id),listCrawlTaskLogs(task.id),listCrawlTaskResults(task.id)]);selectedTask.value=detail;logs.value=logData.items;results.value=resultData.items}
async function poll(){if(!selectedTask.value||!taskActive.value)return;try{await selectTask(selectedTask.value)}catch{/* 下一轮重试 */}}
async function control(action:'pause'|'resume'|'stop'){if(!selectedTask.value)return;const handlers={pause:pauseCrawlTask,resume:resumeCrawlTask,stop:stopCrawlTask};try{selectedTask.value=await handlers[action](selectedTask.value.id)}catch(error){ElMessage.error(error instanceof Error?error.message:'任务控制失败')}}
</script>

<template>
  <section class="crawl-page" v-loading="loading">
    <header class="heading"><div><h1>数据抓取</h1><p>先确定职业类型，再创建可追溯的抓取批次。</p></div><el-tag :type="cookieStatus?.ready?'success':'warning'">{{ cookieStatus?.ready?'登录已就绪':'Cookie未就绪' }}</el-tag></header>
    <main class="layout">
      <aside class="stack">
        <article class="panel">
          <div class="panel-title"><h2>登录凭证</h2><el-button link type="primary" @click="revalidateCookie">重新验证</el-button></div>
          <el-input v-model="cookieText" type="textarea" :rows="4" show-password placeholder="粘贴BOSS Cookie" />
          <el-button class="wide" type="primary" :loading="cookieSaving" @click="handleCookie">验证并保存</el-button>
          <p class="hint">{{ cookieStatus?.message||'等待检查登录状态' }}</p>
        </article>
        <article class="panel">
          <div class="panel-title"><h2>抓取配置</h2><el-button link type="primary" @click="typeDialog=true">新建职业类型</el-button></div>
          <el-form label-position="top">
            <el-form-item label="职业类型（必选）"><el-select v-model="form.career_type_id" placeholder="请先选择职业类型"><el-option v-for="item in careerTypes" :key="item.id" :label="item.name" :value="item.id" /></el-select></el-form-item>
            <el-form-item label="搜索关键词"><el-input v-model="form.keyword" /></el-form-item>
            <div class="two"><el-form-item label="城市"><el-input v-model="form.city" /></el-form-item><el-form-item label="岗位数量"><el-input-number v-model="form.limit" :min="1" :max="30" /></el-form-item></div>
            <el-checkbox v-model="form.risk_acknowledged">我已确认登录状态并同意低频抓取</el-checkbox>
            <el-button class="wide" type="primary" :disabled="!canStart" @click="start">开始抓取</el-button>
          </el-form>
        </article>
      </aside>
      <section class="stack">
        <article class="panel">
          <div class="panel-title"><div><h2>抓取批次</h2><p v-if="selectedTask">{{ selectedTask.batch_name }}</p></div><el-tag v-if="selectedTask">{{ selectedTask.status_label }}</el-tag></div>
          <template v-if="selectedTask">
            <dl class="meta"><div><dt>批次名称</dt><dd>{{ selectedTask.batch_name }}</dd></div><div><dt>职业类型</dt><dd>{{ selectedTask.career_type_name }}</dd></div></dl>
            <el-progress :percentage="progress" />
            <div class="stats"><span>已处理<strong>{{ selectedTask.processed_count }}</strong></span><span>新增<strong>{{ selectedTask.inserted_count }}</strong></span><span>重复<strong>{{ selectedTask.duplicate_count }}</strong></span><span>跳过<strong>{{ selectedTask.skipped_count }}</strong></span></div>
            <div class="actions"><el-button v-if="selectedTask.status==='running'" @click="control('pause')">暂停</el-button><el-button v-if="selectedTask.status==='paused'" type="primary" @click="control('resume')">继续</el-button><el-button v-if="taskActive" type="danger" plain @click="control('stop')">停止</el-button></div>
          </template><el-empty v-else description="尚未创建抓取批次" />
        </article>
        <article class="logs"><div class="panel-title"><h2>实时日志</h2><span>{{ logs.length }}条</span></div><div class="log-body"><p v-for="log in logs" :key="log.id">[{{ log.created_at }}] {{ log.message }}</p><p v-if="!logs.length">等待抓取任务</p></div></article>
      </section>
    </main>
    <article class="panel table-panel"><div class="panel-title"><h2>最近任务</h2><span>{{ tasks.length }}个批次</span></div><el-table :data="tasks" empty-text="暂无抓取批次" @row-click="selectTask"><el-table-column prop="batch_name" label="批次名称" min-width="220" /><el-table-column prop="career_type_name" label="职业类型" width="140" /><el-table-column prop="keyword" label="关键词" /><el-table-column prop="city" label="城市" width="100" /><el-table-column prop="status_label" label="状态" width="110" /></el-table></article>
    <article class="panel table-panel"><div class="panel-title"><h2>本次抓取结果</h2><span>{{ results.length }}条</span></div><el-table :data="results" empty-text="暂无抓取结果"><el-table-column prop="title" label="岗位" min-width="180" /><el-table-column prop="company" label="公司" /><el-table-column prop="salary" label="薪资" width="130" /><el-table-column prop="city" label="城市" width="100" /><el-table-column prop="outcome_label" label="处理结果" width="110" /></el-table></article>
    <el-dialog v-model="typeDialog" title="新建职业类型" width="460px"><el-form label-position="top"><el-form-item label="类型名称"><el-input v-model="typeForm.name" placeholder="例如：Java开发、电商运营" /></el-form-item><el-form-item label="说明"><el-input v-model="typeForm.description" type="textarea" /></el-form-item></el-form><template #footer><el-button @click="typeDialog=false">取消</el-button><el-button type="primary" @click="addCareerType">保存</el-button></template></el-dialog>
  </section>
</template>

<style scoped>
.crawl-page{display:grid;gap:16px;padding:24px;background:#f5f7f9}.heading,.panel-title,.actions{display:flex;align-items:center;justify-content:space-between;gap:12px}.heading h1,.panel h2,.logs h2{margin:0;color:#172333}.heading p,.panel-title p,.hint{margin:5px 0 0;color:#758195}.layout{display:grid;grid-template-columns:380px 1fr;gap:16px}.stack{display:grid;align-content:start;gap:16px}.panel,.logs{padding:18px;border:1px solid #dfe5ea;border-radius:10px;background:#fff}.wide{width:100%;margin-top:12px}.two{display:grid;grid-template-columns:1fr 140px;gap:10px}.meta{display:grid;grid-template-columns:1fr 1fr;gap:10px}.meta div{padding:10px;background:#f6f8fa}.meta dt{color:#758195;font-size:12px}.meta dd{margin:4px 0 0}.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin:14px 0}.stats span{display:grid;padding:12px;background:#f6f8fa;color:#758195}.stats strong{font-size:22px;color:#172333}.actions{justify-content:flex-end}.logs{padding:0;background:#071e34;color:#dbeafe}.logs .panel-title{padding:14px 18px;border-bottom:1px solid #ffffff1a}.logs h2{color:#fff}.log-body{height:250px;overflow:auto;padding:12px 18px;font:12px/1.7 Consolas,monospace}.log-body p{margin:0}.table-panel :deep(.el-table__row){cursor:pointer}@media(max-width:900px){.layout{grid-template-columns:1fr}}@media(max-width:600px){.crawl-page{padding:12px}.two,.meta,.stats{grid-template-columns:1fr 1fr}}
</style>
