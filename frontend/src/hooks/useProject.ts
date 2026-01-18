import { useState, useEffect, useCallback } from 'react';
import { projectApi, documentApi } from '../lib/api';
import type { Project, Document } from '../types';

export function useProject(projectId: string | undefined) {
  const [project, setProject] = useState<Project | null>(null);
  const [documents, setDocuments] = useState<Document[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchProject = useCallback(async () => {
    if (!projectId) {
      setLoading(false);
      return;
    }

    try {
      setLoading(true);
      setError(null);
      const data = await projectApi.get(projectId);
      setProject(data);
    } catch (err) {
      setError('Failed to fetch project');
      console.error(err);
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  const fetchDocuments = useCallback(async () => {
    if (!projectId) return;

    try {
      const data = await documentApi.list(projectId);
      setDocuments(data);
    } catch (err) {
      console.error('Failed to fetch documents:', err);
    }
  }, [projectId]);

  useEffect(() => {
    fetchProject();
    fetchDocuments();
  }, [fetchProject, fetchDocuments]);

  const refresh = useCallback(() => {
    fetchProject();
    fetchDocuments();
  }, [fetchProject, fetchDocuments]);

  return {
    project,
    documents,
    loading,
    error,
    refresh,
  };
}

export function useProjects() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchProjects = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      const data = await projectApi.list();
      setProjects(data.projects);
    } catch (err) {
      setError('Failed to fetch projects');
      console.error(err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchProjects();
  }, [fetchProjects]);

  const createProject = async (data: { title: string; invention_title?: string; technology_domain?: string }) => {
    const project = await projectApi.create(data);
    setProjects((prev) => [project, ...prev]);
    return project;
  };

  const deleteProject = async (projectId: string) => {
    await projectApi.delete(projectId);
    setProjects((prev) => prev.filter((p) => p.id !== projectId));
  };

  return {
    projects,
    loading,
    error,
    refresh: fetchProjects,
    createProject,
    deleteProject,
  };
}
