import { api } from '../lib/api'
import type { Page, ReportRow, ReportSchedule } from '../types/api'

export type ReportListParams = {
  page?: number
  page_size?: number
  sort_by?: string
  sort_order?: 'asc' | 'desc'
  report_type?: string
  status?: string
}

export type GenerateReportPayload = {
  report_type: string
  title?: string
  period_start?: string
  period_end?: string
  formats: Array<'pdf' | 'csv'>
}

export type CreateSchedulePayload = {
  name: string
  report_type: string
  formats: Array<'pdf' | 'csv'>
  cadence: 'daily' | 'weekly' | 'monthly'
  day_of_month?: number
  enabled?: boolean
}

export async function listReports(params: ReportListParams = {}): Promise<Page<ReportRow>> {
  const { data } = await api.get<Page<ReportRow>>('/reports', {
    params: {
      page: params.page ?? 1,
      page_size: params.page_size ?? 20,
      sort_by: params.sort_by ?? 'created_at',
      sort_order: params.sort_order ?? 'desc',
      report_type: params.report_type || undefined,
      status: params.status || undefined,
    },
  })
  return data
}

export async function generateReport(payload: GenerateReportPayload): Promise<ReportRow> {
  const { data } = await api.post<ReportRow>('/reports/generate', payload)
  return data
}

export async function getReport(reportId: string): Promise<ReportRow> {
  const { data } = await api.get<ReportRow>(`/reports/${reportId}`)
  return data
}

export async function downloadReportBlob(
  reportId: string,
  format: 'pdf' | 'csv',
): Promise<{ blob: Blob; filename: string }> {
  const response = await api.get<Blob>(`/reports/${reportId}/download`, {
    params: { format },
    responseType: 'blob',
  })
  const disposition = String(response.headers['content-disposition'] ?? '')
  const match = /filename="?([^"]+)"?/i.exec(disposition)
  const filename = match?.[1] ?? `report.${format}`
  return { blob: response.data, filename }
}

export async function listReportSchedules(): Promise<{
  schedules: ReportSchedule[]
  system_jobs: Record<string, { task?: string; schedule?: string }>
}> {
  const { data } = await api.get<{
    schedules: ReportSchedule[]
    system_jobs: Record<string, { task?: string; schedule?: string }>
  }>('/reports/schedule')
  return data
}

export async function createReportSchedule(
  payload: CreateSchedulePayload,
): Promise<ReportSchedule> {
  const { data } = await api.post<ReportSchedule>('/reports/schedule', payload)
  return data
}

export async function deleteReportSchedule(scheduleId: string): Promise<void> {
  await api.delete(`/reports/schedule/${scheduleId}`)
}

export async function runSchedulesNow(): Promise<{ task_id: string; status: string }> {
  const { data } = await api.post<{ task_id: string; status: string }>('/reports/schedule/run')
  return data
}

export async function enqueueBatchReports(): Promise<{ task_id: string; status: string }> {
  const { data } = await api.post<{ task_id: string; status: string }>('/reports/jobs/generate')
  return data
}

export function triggerBrowserDownload(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob)
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = filename
  anchor.click()
  URL.revokeObjectURL(url)
}
