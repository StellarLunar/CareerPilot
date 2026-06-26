import { http } from './http'

export interface CareerType { id:number; name:string; description:string; enabled:number }
export interface CleaningRule { name:string; phase:'normalize'|'filter'; field:string; operator:string; parameters:Record<string,unknown>; message?:string; enabled?:boolean }
export interface CleaningRuleSetPayload { name:string; career_type_id:number; description?:string; groups:Array<{name:string;logic:'and'|'or';rules:CleaningRule[]}> }
export interface CleaningRuleSet { id:number; career_type_id:number; name:string; version:number; status:string; description?:string }
export interface FailureReason { rule_id?:number; rule_name?:string; field?:string; field_label?:string; actual_value?:unknown; expected_value?:unknown; message:string; matched_at?:string }
export interface CleaningTask { id:number; career_type_id:number; status:string; status_label:string; total_count:number; passed_count:number; rejected_count:number; error_count:number }
export interface CleaningSample { job_career_record_id:number; title?:string; company?:string; outcome:string; outcome_label:string; failure_reasons:FailureReason[]; changes:Array<Record<string,unknown>> }
export interface CleaningPreview { rule_set_id:number; career_type_id:number; scope_type:CleaningScope; crawl_task_id?:number; preview_token:string; counts:{total:number;passed:number;rejected:number;error:number}; samples:CleaningSample[] }
export interface CleaningRecord { id:number; career_type_id:number; career_type_name:string; title:string; company?:string; salary?:string; city?:string; rule_status:string; rule_status_label:string; ai_status:string; ai_status_label:string; cleaned:Record<string,unknown>; failure_reasons:FailureReason[]; ai_score?:number; ai_confidence?:number; ai_summary?:string; ai_reasons:string[]; ai_risks:string[] }
export interface AiCleaningProfile { id:number; career_type_id:number; name:string; target_role:string; pass_score:number; min_confidence:number; model?:string }
export type CleaningScope = 'batch'|'unprocessed'|'rejected'
interface ListResponse<T>{items:T[];count:number}

export async function listCareerTypes(includeDisabled=false){return (await http.get<ListResponse<CareerType>>('/api/career-types',{params:{include_disabled:includeDisabled}})).data}
export async function createCareerType(payload:{name:string;description?:string}){return (await http.post<CareerType>('/api/career-types',payload)).data}
export async function updateCareerType(id:number,payload:Partial<Pick<CareerType,'name'|'description'|'enabled'>>){return (await http.patch<CareerType>(`/api/career-types/${id}`,payload)).data}
export async function listCleaningRuleSets(careerTypeId?:number){return (await http.get<ListResponse<CleaningRuleSet>>('/api/cleaning/rule-sets',{params:{career_type_id:careerTypeId}})).data}
export async function createCleaningRuleSet(payload:CleaningRuleSetPayload){return (await http.post<CleaningRuleSet>('/api/cleaning/rule-sets',payload)).data}
export async function activateCleaningRuleSet(id:number){return (await http.post<CleaningRuleSet>(`/api/cleaning/rule-sets/${id}/activate`)).data}
export async function previewCleaning(payload:{rule_set_id:number;career_type_id:number;scope_type:CleaningScope;crawl_task_id?:number}){return (await http.post<CleaningPreview>('/api/cleaning/preview',payload)).data}
export async function createCleaningTask(payload:{rule_set_id:number;career_type_id:number;scope_type:CleaningScope;preview_token:string;crawl_task_id?:number}){return (await http.post<CleaningTask>('/api/cleaning/tasks',payload)).data}
export async function listCleaningTasks(careerTypeId?:number){return (await http.get<ListResponse<CleaningTask>>('/api/cleaning/tasks',{params:{career_type_id:careerTypeId}})).data}
export async function listCleaningRecords(careerTypeId?:number){return (await http.get<ListResponse<CleaningRecord>>('/api/cleaning/records',{params:{career_type_id:careerTypeId}})).data}
export async function reviewCleaningRecord(id:number,payload:{round:'rule'|'ai';decision:'approve'|'reject';edited_fields?:Record<string,unknown>;note?:string}){return (await http.post<CleaningRecord>(`/api/cleaning/reviews/${id}`,payload)).data}
export async function listAiCleaningProfiles(careerTypeId?:number){return (await http.get<ListResponse<AiCleaningProfile>>('/api/ai-cleaning/profiles',{params:{career_type_id:careerTypeId}})).data}
export async function createAiCleaningProfile(payload:Omit<AiCleaningProfile,'id'>&{focus:string[];blockers:string[]}){return (await http.post<AiCleaningProfile>('/api/ai-cleaning/profiles',payload)).data}
export async function previewAiCleaning(taskId:number,profileId:number){return (await http.post<{count:number;model:string;estimated_tokens:number;estimated_cost:number}>(`/api/cleaning/tasks/${taskId}/ai-preview`,undefined,{params:{profile_id:profileId}})).data}
export async function runAiCleaningTask(payload:{cleaning_task_id:number;profile_id:number;confirmed:boolean;resume_id?:number}){return (await http.post<CleaningTask>('/api/ai-cleaning/tasks',payload)).data}
