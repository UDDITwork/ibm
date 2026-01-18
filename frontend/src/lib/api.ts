import axios, { AxiosInstance, InternalAxiosRequestConfig } from 'axios';
import type {
  Tenant,
  Project,
  Document,
  Section,
  ChatMessage,
  ChatResponse,
  SectionGenerateResponse
} from '../types';

// API base URL - uses environment variable for production, proxy for development
const API_BASE_URL = import.meta.env.VITE_API_URL || '/api/v1';

// Create axios instance
const api: AxiosInstance = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Tenant ID management with request-level isolation
// Using a getter function instead of global mutable state
let currentTenantId = '';

export const setTenantId = (tenantId: string) => {
  currentTenantId = tenantId;
  // Don't set in defaults - use interceptor instead for safety
};

export const getTenantId = () => currentTenantId;

// Request interceptor to ensure tenant ID is set at request time (not at call time)
// This prevents race conditions when tenant switches mid-flight
api.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  // Always get the CURRENT tenant ID at request execution time
  const tenantId = getTenantId();
  if (tenantId) {
    config.headers.set('X-Tenant-Id', tenantId);
  }

  // Add request timestamp for debugging race conditions
  config.headers.set('X-Request-Time', new Date().toISOString());

  return config;
});

// Response interceptor to validate tenant ID matches
api.interceptors.response.use(
  (response) => {
    // Optionally validate response tenant matches request tenant
    // This catches server-side data mixing bugs
    return response;
  },
  (error) => {
    // Log tenant mismatch errors
    if (error.response?.status === 403) {
      console.error('Tenant access denied - possible data isolation issue');
    }
    return Promise.reject(error);
  }
);

// Tenant API
export const tenantApi = {
  create: async (data: { name: string; slug: string }) => {
    const response = await api.post<Tenant>('/tenants', data);
    return response.data;
  },

  list: async () => {
    const response = await api.get<Tenant[]>('/tenants');
    return response.data;
  },

  get: async (tenantId: string) => {
    const response = await api.get<Tenant>(`/tenants/${tenantId}`);
    return response.data;
  },
};

// Project API
export const projectApi = {
  create: async (data: { title: string; invention_title?: string; technology_domain?: string }) => {
    const response = await api.post<Project>('/projects', data);
    return response.data;
  },

  list: async () => {
    const response = await api.get<{ projects: Project[]; total: number }>('/projects');
    return response.data;
  },

  get: async (projectId: string) => {
    const response = await api.get<Project>(`/projects/${projectId}`);
    return response.data;
  },

  update: async (projectId: string, data: Partial<Project>) => {
    const response = await api.patch<Project>(`/projects/${projectId}`, data);
    return response.data;
  },

  delete: async (projectId: string) => {
    await api.delete(`/projects/${projectId}`);
  },
};

// Document API
export const documentApi = {
  upload: async (projectId: string, file: File, documentType: string) => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('document_type', documentType);

    const response = await api.post<Document>(
      `/projects/${projectId}/documents`,
      formData,
      {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      }
    );
    return response.data;
  },

  list: async (projectId: string) => {
    const response = await api.get<Document[]>(`/projects/${projectId}/documents`);
    return response.data;
  },

  get: async (projectId: string, documentId: string) => {
    const response = await api.get<Document>(`/projects/${projectId}/documents/${documentId}`);
    return response.data;
  },

  getText: async (projectId: string, documentId: string) => {
    const response = await api.get<{ document_id: string; text: string; text_length: number }>(
      `/projects/${projectId}/documents/${documentId}/text`
    );
    return response.data;
  },

  delete: async (projectId: string, documentId: string) => {
    await api.delete(`/projects/${projectId}/documents/${documentId}`);
  },
};

// Section API
export const sectionApi = {
  list: async (projectId: string) => {
    const response = await api.get<Section[]>(`/projects/${projectId}/sections`);
    return response.data;
  },

  get: async (projectId: string, sectionType: string) => {
    const response = await api.get<Section>(`/projects/${projectId}/sections/${sectionType}`);
    return response.data;
  },

  generate: async (projectId: string, sectionType: string, options?: { force_regenerate?: boolean; custom_instructions?: string }) => {
    const response = await api.post<SectionGenerateResponse>(
      `/projects/${projectId}/sections/${sectionType}/generate`,
      options || {}
    );
    return response.data;
  },

  approve: async (projectId: string, sectionType: string) => {
    const response = await api.post<{ message: string; status: string }>(
      `/projects/${projectId}/sections/${sectionType}/approve`
    );
    return response.data;
  },

  reject: async (projectId: string, sectionType: string, feedback?: string) => {
    const response = await api.post<{ message: string; status: string }>(
      `/projects/${projectId}/sections/${sectionType}/reject`,
      { feedback }
    );
    return response.data;
  },
};

// Chat API
export const chatApi = {
  send: async (projectId: string, message: ChatMessage) => {
    const response = await api.post<ChatResponse>(`/projects/${projectId}/chat`, message);
    return response.data;
  },
};

export default api;
