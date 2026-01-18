import { useCallback, useState } from 'react';
import { useDropzone } from 'react-dropzone';
import { Upload, FileText, Loader2 } from 'lucide-react';
import { cn } from '../../lib/utils';

interface DocumentUploaderProps {
  onUpload: (file: File, documentType: string) => Promise<void>;
  uploading?: boolean;
}

const DOCUMENT_TYPES = [
  { value: 'idf_pdf', label: 'IDF (PDF)', accept: '.pdf' },
  { value: 'transcription_docx', label: 'Transcription (DOCX)', accept: '.docx,.doc' },
  { value: 'claims_doc', label: 'Claims (DOCX/TXT)', accept: '.docx,.doc,.txt' },
];

export default function DocumentUploader({ onUpload, uploading }: DocumentUploaderProps) {
  const [selectedType, setSelectedType] = useState(DOCUMENT_TYPES[0].value);

  const onDrop = useCallback(
    async (acceptedFiles: File[]) => {
      if (acceptedFiles.length > 0) {
        await onUpload(acceptedFiles[0], selectedType);
      }
    },
    [onUpload, selectedType]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'application/pdf': ['.pdf'],
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
      'application/msword': ['.doc'],
      'text/plain': ['.txt'],
    },
    maxFiles: 1,
    disabled: uploading,
  });

  return (
    <div className="bg-white rounded-lg shadow p-6">
      <h3 className="font-semibold text-gray-900 mb-4">Upload Document</h3>

      {/* Document type selector */}
      <div className="mb-4">
        <label className="block text-sm font-medium text-gray-700 mb-2">Document Type</label>
        <select
          value={selectedType}
          onChange={(e) => setSelectedType(e.target.value)}
          disabled={uploading}
          className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500"
        >
          {DOCUMENT_TYPES.map((type) => (
            <option key={type.value} value={type.value}>
              {type.label}
            </option>
          ))}
        </select>
      </div>

      {/* Dropzone */}
      <div
        {...getRootProps()}
        className={cn(
          'border-2 border-dashed rounded-lg p-8 text-center cursor-pointer transition-colors',
          isDragActive
            ? 'border-primary-500 bg-primary-50'
            : 'border-gray-300 hover:border-primary-400 hover:bg-gray-50',
          uploading && 'opacity-50 cursor-not-allowed'
        )}
      >
        <input {...getInputProps()} />
        {uploading ? (
          <div className="flex flex-col items-center">
            <Loader2 className="h-10 w-10 text-primary-500 animate-spin" />
            <p className="mt-2 text-gray-600">Uploading and processing...</p>
          </div>
        ) : isDragActive ? (
          <div className="flex flex-col items-center">
            <Upload className="h-10 w-10 text-primary-500" />
            <p className="mt-2 text-primary-600">Drop the file here</p>
          </div>
        ) : (
          <div className="flex flex-col items-center">
            <FileText className="h-10 w-10 text-gray-400" />
            <p className="mt-2 text-gray-600">Drag and drop a file here, or click to select</p>
            <p className="text-sm text-gray-500 mt-1">
              Supported: PDF, DOCX, DOC, TXT
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
