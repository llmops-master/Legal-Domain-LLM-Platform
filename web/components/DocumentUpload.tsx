/**
 * Document upload component with drag-and-drop support and metadata input.
 */

import { useState } from 'react';
import { apiClient } from '@/lib/api';

interface UploadProps {
  onUploadSuccess?: (documentId: string, chunksStored: number) => void;
}

export const DocumentUpload = ({ onUploadSuccess }: UploadProps) => {
  const [file, setFile] = useState<File | null>(null);
  const [metadata, setMetadata] = useState({
    jurisdiction: 'NY',
    practice_area: 'Corporate',
    document_type: 'Contract',
  });
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleFileDrop = async (e: React.DragEvent) => {
    e.preventDefault();
    const droppedFile = e.dataTransfer.files[0];
    if (droppedFile) {
      setFile(droppedFile);
    }
  };

  const handleUpload = async () => {
    if (!file) {
      setError('Please select a file');
      return;
    }

    setUploading(true);
    setError(null);

    try {
      // Read file content
      const text = await file.text();
      const documentId = `doc_${Date.now()}_${file.name}`;

      // Upload to backend
      const result = await apiClient.ingestDocument(documentId, text, metadata);

      if (onUploadSuccess) {
        onUploadSuccess(documentId, result.chunks_stored);
      }

      setFile(null);
      alert(`Document uploaded successfully! ${result.chunks_stored} chunks stored.`);
    } catch (err: any) {
      setError(err.message || 'Upload failed');
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="bg-white rounded-lg shadow p-6">
      <h2 className="text-xl font-semibold mb-4">Upload Legal Document</h2>

      <div
        onDrop={handleFileDrop}
        onDragOver={(e) => e.preventDefault()}
        className="border-2 border-dashed border-gray-300 rounded-lg p-8 text-center cursor-pointer hover:border-blue-500"
      >
        <input
          type="file"
          accept=".pdf,.docx,.txt"
          onChange={(e) => setFile(e.target.files?.[0] || null)}
          className="hidden"
          id="file-input"
        />
        <label htmlFor="file-input" className="cursor-pointer block">
          <p className="text-gray-600">Drag and drop your document here or click to browse</p>
          <p className="text-sm text-gray-500 mt-2">Supported: PDF, DOCX, TXT</p>
        </label>
      </div>

      {file && <p className="mt-4 text-sm text-green-600">✓ {file.name} selected</p>}

      <div className="mt-6 space-y-4">
        <div>
          <label className="block text-sm font-medium mb-2">Jurisdiction</label>
          <select
            value={metadata.jurisdiction}
            onChange={(e) => setMetadata({ ...metadata, jurisdiction: e.target.value })}
            className="w-full border rounded px-3 py-2"
          >
            <option>NY</option>
            <option>CA</option>
            <option>TX</option>
            <option>Other</option>
          </select>
        </div>

        <div>
          <label className="block text-sm font-medium mb-2">Practice Area</label>
          <input
            type="text"
            value={metadata.practice_area}
            onChange={(e) => setMetadata({ ...metadata, practice_area: e.target.value })}
            className="w-full border rounded px-3 py-2"
          />
        </div>

        <div>
          <label className="block text-sm font-medium mb-2">Document Type</label>
          <input
            type="text"
            value={metadata.document_type}
            onChange={(e) => setMetadata({ ...metadata, document_type: e.target.value })}
            className="w-full border rounded px-3 py-2"
          />
        </div>
      </div>

      {error && <p className="mt-4 text-red-600 text-sm">{error}</p>}

      <button
        onClick={handleUpload}
        disabled={!file || uploading}
        className="mt-6 w-full bg-blue-600 text-white py-2 px-4 rounded hover:bg-blue-700 disabled:bg-gray-400"
      >
        {uploading ? 'Uploading...' : 'Upload Document'}
      </button>
    </div>
  );
};
