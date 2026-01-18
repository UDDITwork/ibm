import { Link } from 'react-router-dom';
import { FolderKanban, ChevronRight, Trash2 } from 'lucide-react';
import { formatDate, getStatusColor, cn } from '../../lib/utils';
import type { Project } from '../../types';

interface ProjectListProps {
  projects: Project[];
  onDelete?: (projectId: string) => void;
}

export default function ProjectList({ projects, onDelete }: ProjectListProps) {
  if (projects.length === 0) {
    return (
      <div className="bg-white rounded-lg shadow p-8 text-center">
        <FolderKanban className="h-12 w-12 mx-auto text-gray-300" />
        <p className="mt-4 text-gray-600 font-medium">No projects yet</p>
        <p className="mt-1 text-gray-500 text-sm">Create your first patent project to get started</p>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-lg shadow overflow-hidden">
      <ul className="divide-y">
        {projects.map((project) => {
          const completedSections = project.sections.filter((s) => s.status === 'approved').length;
          const totalSections = project.sections.length;
          const progress = totalSections > 0 ? Math.round((completedSections / totalSections) * 100) : 0;

          return (
            <li key={project.id}>
              <Link
                to={`/projects/${project.id}`}
                className="block p-4 hover:bg-gray-50 transition-colors"
              >
                <div className="flex items-center gap-4">
                  <div className="h-12 w-12 bg-primary-100 text-primary-600 rounded-lg flex items-center justify-center flex-shrink-0">
                    <FolderKanban className="h-6 w-6" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <h3 className="font-medium text-gray-900 truncate">{project.title}</h3>
                      <span className={cn('px-2 py-0.5 rounded text-xs font-medium', getStatusColor(project.status))}>
                        {project.status}
                      </span>
                    </div>
                    {project.invention_title && (
                      <p className="text-sm text-gray-500 truncate mt-0.5">{project.invention_title}</p>
                    )}
                    <div className="flex items-center gap-4 mt-2">
                      <div className="flex items-center gap-2">
                        <div className="w-24 h-1.5 bg-gray-200 rounded-full overflow-hidden">
                          <div
                            className="h-full bg-primary-500 transition-all duration-300"
                            style={{ width: `${progress}%` }}
                          />
                        </div>
                        <span className="text-xs text-gray-500">{completedSections}/{totalSections} sections</span>
                      </div>
                      {project.technology_domain && (
                        <span className="text-xs text-gray-400">{project.technology_domain}</span>
                      )}
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="text-sm text-gray-500">{formatDate(project.created_at)}</span>
                    {onDelete && (
                      <button
                        onClick={(e) => {
                          e.preventDefault();
                          onDelete(project.id);
                        }}
                        className="p-2 text-gray-400 hover:text-red-500 hover:bg-red-50 rounded-lg transition-colors"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    )}
                    <ChevronRight className="h-5 w-5 text-gray-400" />
                  </div>
                </div>
              </Link>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
