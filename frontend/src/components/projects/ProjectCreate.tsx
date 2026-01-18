import { useState } from 'react';
import { X, Loader2 } from 'lucide-react';

interface ProjectCreateProps {
  isOpen: boolean;
  onClose: () => void;
  onCreate: (data: { title: string; invention_title?: string; technology_domain?: string }) => Promise<void>;
}

const TECHNOLOGY_DOMAINS = [
  'AI/ML',
  'Cloud Computing',
  'Data Systems',
  'Networking',
  'Security',
  'Mobile',
  'IoT',
  'Blockchain',
  'Other',
];

export default function ProjectCreate({ isOpen, onClose, onCreate }: ProjectCreateProps) {
  const [title, setTitle] = useState('');
  const [inventionTitle, setInventionTitle] = useState('');
  const [technologyDomain, setTechnologyDomain] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  if (!isOpen) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');

    if (!title.trim()) {
      setError('Project title is required');
      return;
    }

    setLoading(true);
    try {
      await onCreate({
        title: title.trim(),
        invention_title: inventionTitle.trim() || undefined,
        technology_domain: technologyDomain || undefined,
      });
      setTitle('');
      setInventionTitle('');
      setTechnologyDomain('');
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create project');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div className="bg-white rounded-lg shadow-lg max-w-md w-full mx-4">
        <div className="flex items-center justify-between p-4 border-b">
          <h2 className="text-lg font-semibold text-gray-900">Create New Project</h2>
          <button
            onClick={onClose}
            className="p-2 text-gray-400 hover:text-gray-600 hover:bg-gray-100 rounded-lg transition-colors"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-4 space-y-4">
          {error && (
            <div className="p-3 bg-red-50 text-red-700 text-sm rounded-lg">
              {error}
            </div>
          )}

          <div>
            <label htmlFor="title" className="block text-sm font-medium text-gray-700 mb-1">
              Project Title *
            </label>
            <input
              id="title"
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g., AI-Powered Patent Analysis System"
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent"
              disabled={loading}
            />
          </div>

          <div>
            <label htmlFor="inventionTitle" className="block text-sm font-medium text-gray-700 mb-1">
              Invention Title
            </label>
            <input
              id="inventionTitle"
              type="text"
              value={inventionTitle}
              onChange={(e) => setInventionTitle(e.target.value)}
              placeholder="e.g., Method for Automated Patent Claims Generation"
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent"
              disabled={loading}
            />
            <p className="text-xs text-gray-500 mt-1">
              The formal title that will appear in the patent application
            </p>
          </div>

          <div>
            <label htmlFor="technologyDomain" className="block text-sm font-medium text-gray-700 mb-1">
              Technology Domain
            </label>
            <select
              id="technologyDomain"
              value={technologyDomain}
              onChange={(e) => setTechnologyDomain(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent"
              disabled={loading}
            >
              <option value="">Select a domain...</option>
              {TECHNOLOGY_DOMAINS.map((domain) => (
                <option key={domain} value={domain}>
                  {domain}
                </option>
              ))}
            </select>
          </div>

          <div className="flex justify-end gap-2 pt-4">
            <button
              type="button"
              onClick={onClose}
              disabled={loading}
              className="px-4 py-2 text-gray-700 hover:bg-gray-100 rounded-lg transition-colors"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={loading}
              className="flex items-center gap-2 px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 disabled:opacity-50 transition-colors"
            >
              {loading && <Loader2 className="h-4 w-4 animate-spin" />}
              Create Project
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
