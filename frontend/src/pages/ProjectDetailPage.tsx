import { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import { ArrowLeft, MessageSquare, FileText, Layers } from 'lucide-react';
import { useProject } from '../hooks/useProject';
import { useSections } from '../hooks/useSections';
import { useDocuments } from '../hooks/useDocuments';
import ChatWindow from '../components/chat/ChatWindow';
import SectionNavigator from '../components/sections/SectionNavigator';
import SectionEditor from '../components/sections/SectionEditor';
import DocumentUploader from '../components/documents/DocumentUploader';
import DocumentList from '../components/documents/DocumentList';
import { cn } from '../lib/utils';
import toast from 'react-hot-toast';
import type { Section } from '../types';

type TabType = 'sections' | 'documents' | 'chat';

export default function ProjectDetailPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const { project, loading: projectLoading, refresh: refreshProject } = useProject(projectId);
  const {
    sections,
    currentSection,
    setCurrentSection,
    loading: sectionsLoading,
    generating,
    refresh: refreshSections,
    generateSection,
    approveSection,
    rejectSection,
    getSection,
  } = useSections(projectId);
  const {
    documents,
    uploading,
    refresh: refreshDocuments,
    uploadDocument,
    deleteDocument,
  } = useDocuments(projectId);

  const [activeTab, setActiveTab] = useState<TabType>('sections');
  const [selectedSection, setSelectedSection] = useState<Section | null>(null);

  // Load full section details when current section changes
  useEffect(() => {
    if (currentSection && projectId) {
      loadSectionDetails(currentSection);
    }
  }, [currentSection, projectId]);

  const loadSectionDetails = async (sectionType: string) => {
    try {
      const section = await getSection(sectionType);
      setSelectedSection(section);
    } catch (err) {
      console.error('Failed to load section details:', err);
    }
  };

  const handleSelectSection = (sectionType: string) => {
    setCurrentSection(sectionType);
  };

  const handleGenerate = async (sectionType: string) => {
    try {
      const result = await generateSection(sectionType, { force_regenerate: true });
      toast.success(result.message);
      await loadSectionDetails(sectionType);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to generate section');
    }
  };

  const handleApprove = async (sectionType: string) => {
    try {
      await approveSection(sectionType);
      toast.success('Section approved');
      await loadSectionDetails(sectionType);
    } catch (err) {
      toast.error('Failed to approve section');
    }
  };

  const handleReject = async (sectionType: string, feedback?: string) => {
    try {
      await rejectSection(sectionType, feedback);
      toast.success('Section rejected');
      await loadSectionDetails(sectionType);
    } catch (err) {
      toast.error('Failed to reject section');
    }
  };

  const handleUpload = async (file: File, documentType: string) => {
    try {
      await uploadDocument(file, documentType);
      toast.success('Document uploaded and processed');
      await refreshDocuments();
    } catch (err) {
      toast.error('Failed to upload document');
    }
  };

  const handleDeleteDocument = async (documentId: string) => {
    if (!confirm('Are you sure you want to delete this document?')) return;
    try {
      await deleteDocument(documentId);
      toast.success('Document deleted');
    } catch (err) {
      toast.error('Failed to delete document');
    }
  };

  if (projectLoading || sectionsLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600"></div>
      </div>
    );
  }

  if (!project) {
    return (
      <div className="text-center py-12">
        <p className="text-gray-600">Project not found</p>
        <Link to="/projects" className="text-primary-600 hover:text-primary-700 mt-2 inline-block">
          Back to Projects
        </Link>
      </div>
    );
  }

  const tabs = [
    { id: 'sections' as const, label: 'Sections', icon: Layers },
    { id: 'documents' as const, label: 'Documents', icon: FileText },
    { id: 'chat' as const, label: 'Chat', icon: MessageSquare },
  ];

  return (
    <div className="h-[calc(100vh-8rem)] flex flex-col">
      {/* Header */}
      <div className="flex items-center gap-4 mb-4">
        <Link
          to="/projects"
          className="p-2 text-gray-500 hover:text-gray-700 hover:bg-gray-100 rounded-lg transition-colors"
        >
          <ArrowLeft className="h-5 w-5" />
        </Link>
        <div className="flex-1">
          <h1 className="text-xl font-bold text-gray-900">{project.title}</h1>
          {project.invention_title && (
            <p className="text-sm text-gray-500">{project.invention_title}</p>
          )}
        </div>

        {/* Tab navigation */}
        <div className="flex bg-gray-100 rounded-lg p-1">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={cn(
                'flex items-center gap-2 px-4 py-2 rounded-md text-sm font-medium transition-colors',
                activeTab === tab.id
                  ? 'bg-white text-gray-900 shadow'
                  : 'text-gray-600 hover:text-gray-900'
              )}
            >
              <tab.icon className="h-4 w-4" />
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      {/* Content */}
      <div className="flex-1 min-h-0">
        {activeTab === 'sections' && (
          <div className="grid grid-cols-4 gap-4 h-full">
            <div className="col-span-1">
              <SectionNavigator
                sections={sections}
                currentSection={currentSection}
                onSelectSection={handleSelectSection}
                disabled={generating}
              />
            </div>
            <div className="col-span-3">
              <SectionEditor
                section={selectedSection}
                onGenerate={handleGenerate}
                onApprove={handleApprove}
                onReject={handleReject}
                generating={generating}
              />
            </div>
          </div>
        )}

        {activeTab === 'documents' && (
          <div className="grid grid-cols-2 gap-4 h-full">
            <DocumentUploader onUpload={handleUpload} uploading={uploading} />
            <DocumentList documents={documents} onDelete={handleDeleteDocument} />
          </div>
        )}

        {activeTab === 'chat' && (
          <div className="h-full">
            <ChatWindow projectId={projectId!} />
          </div>
        )}
      </div>
    </div>
  );
}
