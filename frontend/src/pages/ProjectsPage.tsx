import { useState } from 'react';
import { Plus } from 'lucide-react';
import { useProjects } from '../hooks/useProject';
import ProjectList from '../components/projects/ProjectList';
import ProjectCreate from '../components/projects/ProjectCreate';
import toast from 'react-hot-toast';

export default function ProjectsPage() {
  const { projects, loading, createProject, deleteProject } = useProjects();
  const [showCreate, setShowCreate] = useState(false);

  const handleCreate = async (data: { title: string; invention_title?: string; technology_domain?: string }) => {
    try {
      await createProject(data);
      toast.success('Project created successfully');
    } catch (err) {
      toast.error('Failed to create project');
      throw err;
    }
  };

  const handleDelete = async (projectId: string) => {
    if (!confirm('Are you sure you want to delete this project? This action cannot be undone.')) {
      return;
    }

    try {
      await deleteProject(projectId);
      toast.success('Project deleted');
    } catch (err) {
      toast.error('Failed to delete project');
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Projects</h1>
          <p className="text-gray-600 mt-1">Manage your patent drafting projects</p>
        </div>
        <button
          onClick={() => setShowCreate(true)}
          className="flex items-center gap-2 px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition-colors"
        >
          <Plus className="h-5 w-5" />
          New Project
        </button>
      </div>

      {/* Projects list */}
      <ProjectList projects={projects} onDelete={handleDelete} />

      {/* Create modal */}
      <ProjectCreate isOpen={showCreate} onClose={() => setShowCreate(false)} onCreate={handleCreate} />
    </div>
  );
}
