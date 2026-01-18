import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { FolderKanban, FileText, CheckCircle, Clock, Plus } from 'lucide-react';
import { useProjects } from '../hooks/useProject';
import ProjectCreate from '../components/projects/ProjectCreate';

export default function Dashboard() {
  const { projects, loading, createProject } = useProjects();
  const [showCreate, setShowCreate] = useState(false);

  // Calculate stats
  const totalProjects = projects.length;
  const completedProjects = projects.filter((p) => p.status === 'completed').length;
  const inProgressProjects = projects.filter((p) => p.status === 'in_progress' || p.status === 'review').length;

  const totalSections = projects.reduce((acc, p) => acc + p.sections.length, 0);
  const completedSections = projects.reduce(
    (acc, p) => acc + p.sections.filter((s) => s.status === 'approved').length,
    0
  );

  const stats = [
    {
      label: 'Total Projects',
      value: totalProjects,
      icon: FolderKanban,
      color: 'bg-blue-100 text-blue-600',
    },
    {
      label: 'In Progress',
      value: inProgressProjects,
      icon: Clock,
      color: 'bg-yellow-100 text-yellow-600',
    },
    {
      label: 'Completed Projects',
      value: completedProjects,
      icon: CheckCircle,
      color: 'bg-green-100 text-green-600',
    },
    {
      label: 'Sections Approved',
      value: `${completedSections}/${totalSections}`,
      icon: FileText,
      color: 'bg-purple-100 text-purple-600',
    },
  ];

  const handleCreate = async (data: { title: string; invention_title?: string; technology_domain?: string }) => {
    await createProject(data);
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
          <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
          <p className="text-gray-600 mt-1">Overview of your patent drafting projects</p>
        </div>
        <button
          onClick={() => setShowCreate(true)}
          className="flex items-center gap-2 px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition-colors"
        >
          <Plus className="h-5 w-5" />
          New Project
        </button>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {stats.map((stat) => (
          <div key={stat.label} className="bg-white rounded-lg shadow p-6">
            <div className="flex items-center gap-4">
              <div className={`h-12 w-12 rounded-lg flex items-center justify-center ${stat.color}`}>
                <stat.icon className="h-6 w-6" />
              </div>
              <div>
                <p className="text-2xl font-bold text-gray-900">{stat.value}</p>
                <p className="text-sm text-gray-500">{stat.label}</p>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Recent Projects */}
      <div className="bg-white rounded-lg shadow">
        <div className="p-4 border-b flex items-center justify-between">
          <h2 className="font-semibold text-gray-900">Recent Projects</h2>
          <Link to="/projects" className="text-sm text-primary-600 hover:text-primary-700">
            View all
          </Link>
        </div>
        {projects.length === 0 ? (
          <div className="p-8 text-center">
            <FolderKanban className="h-12 w-12 mx-auto text-gray-300" />
            <p className="mt-4 text-gray-600 font-medium">No projects yet</p>
            <p className="mt-1 text-gray-500 text-sm">Create your first patent project to get started</p>
            <button
              onClick={() => setShowCreate(true)}
              className="mt-4 px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition-colors"
            >
              Create Project
            </button>
          </div>
        ) : (
          <ul className="divide-y">
            {projects.slice(0, 5).map((project) => {
              const completedCount = project.sections.filter((s) => s.status === 'approved').length;
              const totalCount = project.sections.length;
              const progress = totalCount > 0 ? Math.round((completedCount / totalCount) * 100) : 0;

              return (
                <li key={project.id}>
                  <Link to={`/projects/${project.id}`} className="block p-4 hover:bg-gray-50 transition-colors">
                    <div className="flex items-center justify-between">
                      <div>
                        <p className="font-medium text-gray-900">{project.title}</p>
                        {project.invention_title && (
                          <p className="text-sm text-gray-500 mt-0.5">{project.invention_title}</p>
                        )}
                      </div>
                      <div className="flex items-center gap-4">
                        <div className="text-right">
                          <p className="text-sm font-medium text-gray-900">{progress}%</p>
                          <p className="text-xs text-gray-500">{completedCount}/{totalCount} sections</p>
                        </div>
                        <div className="w-24 h-2 bg-gray-200 rounded-full overflow-hidden">
                          <div
                            className="h-full bg-primary-500 transition-all duration-300"
                            style={{ width: `${progress}%` }}
                          />
                        </div>
                      </div>
                    </div>
                  </Link>
                </li>
              );
            })}
          </ul>
        )}
      </div>

      {/* Quick Start Guide */}
      <div className="bg-gradient-to-r from-primary-600 to-primary-700 rounded-lg shadow p-6 text-white">
        <h2 className="text-lg font-semibold">Quick Start Guide</h2>
        <div className="mt-4 grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="bg-white/10 rounded-lg p-4">
            <div className="text-2xl font-bold">1</div>
            <p className="mt-2 font-medium">Create a Project</p>
            <p className="mt-1 text-sm text-white/80">Start by creating a new patent project with basic details</p>
          </div>
          <div className="bg-white/10 rounded-lg p-4">
            <div className="text-2xl font-bold">2</div>
            <p className="mt-2 font-medium">Upload Documents</p>
            <p className="mt-1 text-sm text-white/80">Upload IDF, transcription, and claims documents</p>
          </div>
          <div className="bg-white/10 rounded-lg p-4">
            <div className="text-2xl font-bold">3</div>
            <p className="mt-2 font-medium">Generate Sections</p>
            <p className="mt-1 text-sm text-white/80">Use AI to generate and review patent sections</p>
          </div>
        </div>
      </div>

      <ProjectCreate isOpen={showCreate} onClose={() => setShowCreate(false)} onCreate={handleCreate} />
    </div>
  );
}
