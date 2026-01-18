import { useState, useEffect, useCallback } from 'react';
import { sectionApi } from '../lib/api';
import type { Section, SectionGenerateResponse } from '../types';

export function useSections(projectId: string | undefined) {
  const [sections, setSections] = useState<Section[]>([]);
  const [currentSection, setCurrentSection] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchSections = useCallback(async () => {
    if (!projectId) {
      setLoading(false);
      return;
    }

    try {
      setLoading(true);
      setError(null);
      const data = await sectionApi.list(projectId);
      setSections(data);

      // Set current section to first pending or in-progress section
      const nextSection = data.find(
        (s) => s.status === 'pending' || s.status === 'generating'
      );
      if (nextSection) {
        setCurrentSection(nextSection.section_type);
      }
    } catch (err) {
      setError('Failed to fetch sections');
      console.error(err);
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  useEffect(() => {
    fetchSections();
  }, [fetchSections]);

  const generateSection = async (
    sectionType: string,
    options?: { force_regenerate?: boolean; custom_instructions?: string }
  ): Promise<SectionGenerateResponse> => {
    if (!projectId) throw new Error('No project ID');

    setGenerating(true);
    try {
      const result = await sectionApi.generate(projectId, sectionType, options);
      await fetchSections(); // Refresh sections
      return result;
    } finally {
      setGenerating(false);
    }
  };

  const approveSection = async (sectionType: string) => {
    if (!projectId) throw new Error('No project ID');

    await sectionApi.approve(projectId, sectionType);
    await fetchSections();
  };

  const rejectSection = async (sectionType: string, feedback?: string) => {
    if (!projectId) throw new Error('No project ID');

    await sectionApi.reject(projectId, sectionType, feedback);
    await fetchSections();
  };

  const getSection = async (sectionType: string) => {
    if (!projectId) throw new Error('No project ID');

    return sectionApi.get(projectId, sectionType);
  };

  return {
    sections,
    currentSection,
    setCurrentSection,
    loading,
    generating,
    error,
    refresh: fetchSections,
    generateSection,
    approveSection,
    rejectSection,
    getSection,
  };
}
