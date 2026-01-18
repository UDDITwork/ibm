import { CheckCircle, Circle, Loader2, XCircle, AlertCircle } from 'lucide-react';
import { cn } from '../../lib/utils';
import { SECTION_DISPLAY_NAMES } from '../../types';
import type { Section } from '../../types';

interface SectionNavigatorProps {
  sections: Section[];
  currentSection: string | null;
  onSelectSection: (sectionType: string) => void;
  disabled?: boolean;
}

export default function SectionNavigator({
  sections,
  currentSection,
  onSelectSection,
  disabled,
}: SectionNavigatorProps) {
  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'approved':
        return <CheckCircle className="h-4 w-4 text-green-500" />;
      case 'generating':
        return <Loader2 className="h-4 w-4 text-blue-500 animate-spin" />;
      case 'review':
        return <AlertCircle className="h-4 w-4 text-yellow-500" />;
      case 'rejected':
        return <XCircle className="h-4 w-4 text-red-500" />;
      case 'pending':
      default:
        return <Circle className="h-4 w-4 text-gray-300" />;
    }
  };

  const getStatusLabel = (status: string) => {
    switch (status) {
      case 'approved':
        return 'Approved';
      case 'generating':
        return 'Generating...';
      case 'review':
        return 'In Review';
      case 'rejected':
        return 'Rejected';
      case 'pending':
      default:
        return 'Pending';
    }
  };

  // Calculate progress
  const completedCount = sections.filter((s) => s.status === 'approved').length;
  const progressPercent = Math.round((completedCount / sections.length) * 100);

  return (
    <div className="bg-white rounded-lg shadow h-full flex flex-col">
      {/* Header */}
      <div className="p-4 border-b">
        <h3 className="font-semibold text-gray-900">Patent Sections</h3>
        <div className="mt-2">
          <div className="flex items-center justify-between text-sm text-gray-600 mb-1">
            <span>Progress</span>
            <span>{completedCount} / {sections.length}</span>
          </div>
          <div className="h-2 bg-gray-200 rounded-full overflow-hidden">
            <div
              className="h-full bg-primary-500 transition-all duration-300"
              style={{ width: `${progressPercent}%` }}
            />
          </div>
        </div>
      </div>

      {/* Section list */}
      <div className="flex-1 overflow-y-auto p-2">
        <div className="space-y-1">
          {sections.map((section) => {
            const isActive = currentSection === section.section_type;
            const displayName = SECTION_DISPLAY_NAMES[section.section_type] || section.section_type;

            return (
              <button
                key={section.id}
                onClick={() => onSelectSection(section.section_type)}
                disabled={disabled}
                className={cn(
                  'w-full flex items-center gap-3 px-3 py-2 rounded-lg text-left text-sm transition-colors',
                  isActive
                    ? 'bg-primary-50 border border-primary-200'
                    : 'hover:bg-gray-50',
                  disabled && 'opacity-50 cursor-not-allowed'
                )}
              >
                {getStatusIcon(section.status)}
                <div className="flex-1 min-w-0">
                  <p className={cn('font-medium truncate', isActive ? 'text-primary-700' : 'text-gray-700')}>
                    {displayName}
                  </p>
                  <p className="text-xs text-gray-500">
                    {getStatusLabel(section.status)}
                    {section.current_version > 0 && ` (v${section.current_version})`}
                  </p>
                </div>
              </button>
            );
          })}
        </div>
      </div>
    </div>
  );
}
