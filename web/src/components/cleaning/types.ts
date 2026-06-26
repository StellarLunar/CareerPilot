import type { CleaningRule } from '@/api/cleaning'

export type EditableRule = CleaningRule & { valueText: string }

export interface CleaningMetric {
  label: string
  value: number | string
  hint: string
  tone?: 'teal' | 'navy' | 'orange' | 'purple'
}

export interface CleaningStage {
  index: number
  title: string
  description: string
  state: 'done' | 'active' | 'waiting'
}

export interface AiFormState {
  name: string
  target_role: string
  focusText: string
  blockersText: string
  pass_score: number
  min_confidence: number
  model: string
}
