import { beforeEach, describe, expect, it, vi } from 'vitest'
vi.mock('../http',()=>({http:{get:vi.fn(),put:vi.fn(),post:vi.fn()}}))
import { http } from '../http'
import { createCrawlTask, getCookieStatus, pauseCrawlTask, saveCookie } from '../crawl'

describe('抓取接口',()=>{
  beforeEach(()=>vi.clearAllMocks())
  it('读取并保存Cookie',async()=>{vi.mocked(http.get).mockResolvedValueOnce({data:{configured:true,ready:true}});vi.mocked(http.put).mockResolvedValueOnce({data:{validation_status:'valid'}});await getCookieStatus();await saveCookie('zp_at=secret');expect(http.put).toHaveBeenCalledWith('/api/crawl/cookies',{content:'zp_at=secret'})})
  it('创建任务时提交职业类型',async()=>{vi.mocked(http.post).mockResolvedValue({data:{id:7,status:'pending'}});await createCrawlTask({career_type_id:2,keyword:'Python',city:'深圳',limit:3,risk_acknowledged:true});await pauseCrawlTask(7);expect(http.post).toHaveBeenNthCalledWith(1,'/api/crawl/tasks',{career_type_id:2,keyword:'Python',city:'深圳',limit:3,risk_acknowledged:true})})
})
