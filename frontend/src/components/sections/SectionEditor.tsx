import { useState } from 'react';
import { Play, Check, X, RefreshCw, Loader2, AlertTriangle } from 'lucide-react';
import { cn, getStatusColor } from '../../lib/utils';
import { SECTION_DISPLAY_NAMES } from '../../types';
import type { Section, ReviewResult } from '../../types';

interface SectionEditorProps {
  section: Section | null;
  onGenerate: (sectionType: string) => Promise<void>;
  onApprove: (sectionType: string) => Promise<void>;
  onReject: (sectionType: string, feedback?: string) => Promise<void>;
  generating?: boolean;
}

export default function SectionEditor({
  section,
  onGenerate,
  onApprove,
  onReject,
  generating,
}: SectionEditorProps) {
  const [showRejectDialog, setShowRejectDialog] = useState(false);
  const [rejectFeedback, setRejectFeedback] = useState('');

  if (!section) {
    return (
      <div className="bg-white rounded-lg shadow h-full flex items-center justify-center text-gray-500">
        Select a section to view or edit
      </div>
    );
  }

  const displayName = SECTION_DISPLAY_NAMES[section.section_type] || section.section_type;
  const draft = section.current_draft;

  const handleGenerate = async () => {
    await onGenerate(section.section_type);
  };

  const handleApprove = async () => {
    await onApprove(section.section_type);
  };

  const handleReject = async () => {
    await onReject(section.section_type, rejectFeedback);
    setShowRejectDialog(false);
    setRejectFeedback('');
  };

  return (
    <div className="bg-white rounded-lg shadow h-full flex flex-col">
      {/* Header */}
      <div className="p-4 border-b">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-lg font-semibold text-gray-900">{displayName}</h2>
            <div className="flex items-center gap-2 mt-1">
              <span className={cn('px-2 py-0.5 rounded text-xs font-medium', getStatusColor(section.status))}>
                {section.status}
              </span>
              {draft && (
                <>
                  <span className="text-sm text-gray-500">v{draft.version}</span>
                  {draft.compliance_score != null && (
                    <span className={cn(
                      'px-2 py-0.5 rounded text-xs font-medium',
                      draft.compliance_score >= 80
                        ? 'bg-green-100 text-green-700'
                        : draft.compliance_score >= 50
                        ? 'bg-yellow-100 text-yellow-700'
                        : 'bg-red-100 text-red-700'
                    )}>
                      {draft.compliance_score.toFixed(1)}%
                    </span>
                  )}
                </>
              )}
            </div>
          </div>

          <div className="flex items-center gap-2">
            {section.status === 'pending' && (
              <button
                onClick={handleGenerate}
                disabled={generating}
                className="flex items-center gap-2 px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 disabled:opacity-50 transition-colors"
              >
                {generating ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Play className="h-4 w-4" />
                )}
                Generate
              </button>
            )}

            {(section.status === 'review' || section.status === 'rejected') && (
              <>
                <button
                  onClick={handleApprove}
                  disabled={generating}
                  className="flex items-center gap-2 px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:opacity-50 transition-colors"
                >
                  <Check className="h-4 w-4" />
                  Approve
                </button>
                <button
                  onClick={() => setShowRejectDialog(true)}
                  disabled={generating}
                  className="flex items-center gap-2 px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 disabled:opacity-50 transition-colors"
                >
                  <X className="h-4 w-4" />
                  Reject
                </button>
                <button
                  onClick={handleGenerate}
                  disabled={generating}
                  className="flex items-center gap-2 px-4 py-2 bg-gray-600 text-white rounded-lg hover:bg-gray-700 disabled:opacity-50 transition-colors"
                >
                  {generating ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    <RefreshCw className="h-4 w-4" />
                  )}
                  Regenerate
                </button>
              </>
            )}

            {section.status === 'approved' && (
              <button
                onClick={handleGenerate}
                disabled={generating}
                className="flex items-center gap-2 px-4 py-2 bg-gray-600 text-white rounded-lg hover:bg-gray-700 disabled:opacity-50 transition-colors"
              >
                {generating ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <RefreshCw className="h-4 w-4" />
                )}
                Regenerate
              </button>
            )}
          </div>
        </div>
      </div>

      {/* Content area */}
      <div className="flex-1 overflow-y-auto p-4">
        {generating && (
          <div className="flex items-center justify-center py-8">
            <div className="text-center">
              <Loader2 className="h-8 w-8 animate-spin text-primary-500 mx-auto" />
              <p className="mt-2 text-gray-600">Generating section...</p>
              <p className="text-sm text-gray-500">This may take a moment</p>
            </div>
          </div>
        )}

        {!generating && draft && (
          <div className="space-y-4">
            {/* Review warnings */}
            {draft.review_results && draft.review_results.length > 0 && (
              <div className="p-4 bg-yellow-50 border border-yellow-200 rounded-lg">
                <div className="flex items-center gap-2 text-yellow-800 font-medium mb-2">
                  <AlertTriangle className="h-4 w-4" />
                  Review Issues ({draft.review_results.length})
                </div>
                <ul className="space-y-2 text-sm">
                  {draft.review_results.map((result) => (
                    <li key={result.id} className="flex items-start gap-2">
                      <span className={cn(
                        'px-1.5 py-0.5 rounded text-xs font-medium flex-shrink-0',
                        result.status === 'failed' ? 'bg-red-100 text-red-700' : 'bg-yellow-100 text-yellow-700'
                      )}>
                        {result.rule_category}
                      </span>
                      <div>
                        <p className="text-gray-700">{result.rule_name}</p>
                        {result.suggestion && (
                          <p className="text-gray-500 text-xs mt-0.5">{result.suggestion}</p>
                        )}
                      </div>
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {/* Content */}
            <div className="prose prose-sm max-w-none">
              <pre className="whitespace-pre-wrap font-sans text-gray-700 bg-gray-50 p-4 rounded-lg">
                {draft.content}
              </pre>
            </div>

            {/* Metadata */}
            <div className="flex items-center gap-4 text-sm text-gray-500 pt-4 border-t">
              <span>Words: {draft.word_count || 'N/A'}</span>
              <span>Paragraphs: {draft.paragraph_count || 'N/A'}</span>
              <span>Generated by: {draft.generated_by}</span>
            </div>
          </div>
        )}

        {!generating && !draft && (
          <div className="flex items-center justify-center h-full text-gray-500">
            <div className="text-center">
              <p>No content generated yet</p>
              <p className="text-sm mt-1">Click "Generate" to create this section</p>
            </div>
          </div>
        )}
      </div>

      {/* Reject dialog */}
      {showRejectDialog && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg shadow-lg p-6 max-w-md w-full mx-4">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Reject Section</h3>
            <textarea
              value={rejectFeedback}
              onChange={(e) => setRejectFeedback(e.target.value)}
              placeholder="Optional feedback for regeneration..."
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500 h-24 resize-none"
            />
            <div className="flex justify-end gap-2 mt-4">
              <button
                onClick={() => setShowRejectDialog(false)}
                className="px-4 py-2 text-gray-700 hover:bg-gray-100 rounded-lg transition-colors"
              >
                Cancel
              </button>
              <button
                onClick={handleReject}
                className="px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 transition-colors"
              >
                Reject
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
