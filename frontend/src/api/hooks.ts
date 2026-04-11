import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import api from './client'

// === Auth ===
export function useLogin() {
  return useMutation({
    mutationFn: (data: { email: string; password: string }) =>
      api.post('/auth/login', data).then(r => r.data),
  })
}

export function useRegister() {
  return useMutation({
    mutationFn: (data: { email: string; password: string; full_name: string }) =>
      api.post('/auth/register', data).then(r => r.data),
  })
}

// === Projects ===
export function useProjects() {
  return useQuery({
    queryKey: ['projects'],
    queryFn: () => api.get('/projects').then(r => r.data),
  })
}

export function useProject(id: string) {
  return useQuery({
    queryKey: ['project', id],
    queryFn: () => api.get(`/projects/${id}`).then(r => r.data),
    enabled: !!id,
  })
}

export function useCreateProject() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: { name: string; description?: string }) =>
      api.post('/projects', data).then(r => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['projects'] }),
  })
}

export function useDeleteProject() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => api.delete(`/projects/${id}`).then(r => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['projects'] }),
  })
}

// === Documents ===
export function useDocuments(projectId: string) {
  return useQuery({
    queryKey: ['documents', projectId],
    queryFn: () => api.get(`/documents/projects/${projectId}/documents`).then(r => r.data),
    enabled: !!projectId,
  })
}

export function useDocument(docId: string) {
  return useQuery({
    queryKey: ['document', docId],
    queryFn: () => api.get(`/documents/${docId}`).then(r => r.data),
    enabled: !!docId,
  })
}

export function useUploadDocuments(projectId: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (files: File[]) => {
      const formData = new FormData()
      files.forEach(f => formData.append('files', f))
      return api.post(`/documents/projects/${projectId}/upload`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      }).then(r => r.data)
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ['documents', projectId] }),
  })
}

export function useUpdateField() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ fieldId, data }: { fieldId: string; data: any }) =>
      api.put(`/documents/fields/${fieldId}`, data).then(r => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['document'] }),
  })
}

// === Templates ===
export function useTemplates() {
  return useQuery({
    queryKey: ['templates'],
    queryFn: () => api.get('/templates').then(r => r.data),
  })
}

// === Settings ===
export function useProviders() {
  return useQuery({
    queryKey: ['providers'],
    queryFn: () => api.get('/settings/ai-providers').then(r => r.data),
  })
}

export function useCurrentProvider() {
  return useQuery({
    queryKey: ['currentProvider'],
    queryFn: () => api.get('/settings/ai-provider').then(r => r.data),
  })
}

export function useSetProvider() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: { provider: string; api_key?: string }) =>
      api.put('/settings/ai-provider', data).then(r => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['currentProvider'] }),
  })
}

// === Agent (HTTP fallback) ===
export function useSendAgentMessage(projectId: string) {
  return useMutation({
    mutationFn: (message: string) =>
      api.post(`/agent/${projectId}/message`, { message }).then(r => r.data),
  })
}
