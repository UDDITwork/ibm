import { FileText, Trash2, CheckCircle } from 'lucide-react';
import { formatFileSize, formatDate, cn } from '../../lib/utils';
import type { Document } from '../../types';

interface DocumentListProps {
  documents: Document[];
  onDelete?: (documentId: string) => void;
}

const DOCUMENT_TYPE_LABELS: Record<string, string> = {
  idf_pdf: 'IDF (PDF)',
  transcription_docx: 'Transcription',
  claims_doc: 'Claims',
};

const DOCUMENT_TYPE_COLORS: Record<string, string> = {
  idf_pdf: 'bg-blue-100 text-blue-700',
  transcription_docx: 'bg-purple-100 text-purple-700',
  claims_doc: 'bg-green-100 text-green-700',
};

export default function DocumentList({ documents, onDelete }: DocumentListProps) {
  if (documents.length === 0) {
    return (
      <div className="bg-white rounded-lg shadow p-6 text-center text-gray-500">
        <FileText className="h-10 w-10 mx-auto text-gray-300" />
        <p className="mt-2">No documents uploaded yet</p>
        <p className="text-sm mt-1">Upload an IDF, transcription, or claims document to get started</p>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-lg shadow">
      <div className="p-4 border-b">
        <h3 className="font-semibold text-gray-900">Uploaded Documents</h3>
      </div>
      <ul className="divide-y">
        {documents.map((doc) => (
          <li key={doc.id} className="p-4 hover:bg-gray-50 transition-colors">
            <div className="flex items-center gap-4">
              <div className="h-10 w-10 bg-gray-100 rounded-lg flex items-center justify-center flex-shrink-0">
                <FileText className="h-5 w-5 text-gray-500" />
              </div>
              <div className="flex-1 min-w-0">
                <p className="font-medium text-gray-900 truncate">
                  {doc.original_filename || 'Unnamed document'}
                </p>
                <div className="flex items-center gap-2 mt-1">
                  <span className={cn('px-2 py-0.5 rounded text-xs font-medium', DOCUMENT_TYPE_COLORS[doc.document_type] || 'bg-gray-100 text-gray-700')}>
                    {DOCUMENT_TYPE_LABELS[doc.document_type] || doc.document_type}
                  </span>
                  <span className="text-xs text-gray-500">{formatFileSize(doc.file_size)}</span>
                  {doc.has_extracted_text && (
                    <span className="flex items-center gap-1 text-xs text-green-600">
                      <CheckCircle className="h-3 w-3" />
                      Processed
                    </span>
                  )}
                </div>
              </div>
              <div className="text-sm text-gray-500">
                {formatDate(doc.created_at)}
              </div>
              {onDelete && (
                <button
                  onClick={() => onDelete(doc.id)}
                  className="p-2 text-gray-400 hover:text-red-500 hover:bg-red-50 rounded-lg transition-colors"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              )}
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}
