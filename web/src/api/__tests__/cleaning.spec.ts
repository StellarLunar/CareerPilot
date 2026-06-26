import { beforeEach, describe, expect, it, vi } from 'vitest'
vi.mock('../http',()=>({http:{get:vi.fn(),post:vi.fn(),patch:vi.fn()}}))
import { http } from '../http'
import { createCleaningTask, previewCleaning, reviewCleaningRecord, runAiCleaningTask } from '../cleaning'

describe('清洗接口',()=>{
  beforeEach(()=>vi.clearAllMocks())
  it('携带职业类型和范围预览并启动第一轮',async()=>{
    vi.mocked(http.post).mockResolvedValue({data:{}})
    await previewCleaning({rule_set_id:3,career_type_id:2,scope_type:'unprocessed'})
    await createCleaningTask({rule_set_id:3,career_type_id:2,scope_type:'unprocessed',preview_token:'token'})
    expect(http.post).toHaveBeenNthCalledWith(1,'/api/cleaning/preview',{rule_set_id:3,career_type_id:2,scope_type:'unprocessed'})
    expect(http.post).toHaveBeenNthCalledWith(2,'/api/cleaning/tasks',{rule_set_id:3,career_type_id:2,scope_type:'unprocessed',preview_token:'token'})
  })
  it('启动AI并提交指定轮次人工复审',async()=>{
    vi.mocked(http.post).mockResolvedValue({data:{}})
    await runAiCleaningTask({cleaning_task_id:5,profile_id:2,confirmed:true})
    await reviewCleaningRecord(9,{round:'rule',decision:'approve',edited_fields:{city:'深圳'},note:'已核验'})
    expect(http.post).toHaveBeenNthCalledWith(2,'/api/cleaning/reviews/9',{round:'rule',decision:'approve',edited_fields:{city:'深圳'},note:'已核验'})
  })
})
