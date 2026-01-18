import { useState, useCallback } from 'react';
import { documentApi } from '../lib/api';
import type { Document } from '../types';

export function useDocuments(projectId: string | undefined) {
  const [documents, setDocuments] = useState<Document[]>([]);
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchDocuments = useCallback(async () => {
    if (!projectId) return;

    try {
      setLoading(true);
      setError(null);
      const data = await documentApi.list(projectId);
      setDocuments(data);
    } catch (err) {
      setError('Failed to fetch documents');
      console.error(err);
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  const uploadDocument = async (file: File, documentType: string) => {
    if (!projectId) throw new Error('No project ID');

    setUploading(true);
    try {
      const doc = await documentApi.upload(projectId, file, documentType);
      setDocuments((prev) => [...prev, doc]);
      return doc;
    } finally {
      setUploading(false);
    }
  };

  const deleteDocument = async (documentId: string) => {
    if (!projectId) throw new Error('No project ID');

    await documentApi.delete(projectId, documentId);
    setDocuments((prev) => prev.filter((d) => d.id !== documentId));
  };

  const getDocumentText = async (documentId: string) => {
    if (!projectId) throw new Error('No project ID');

    return documentApi.getText(projectId, documentId);
  };

  return {
    documents,
    loading,
    uploading,
    error,
    refresh: fetchDocuments,
    uploadDocument,
    deleteDocument,
    getDocumentText,
  };
}
