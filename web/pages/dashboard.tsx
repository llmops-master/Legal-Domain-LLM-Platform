/**
 * Dashboard page showing recent documents and projects.
 */

import { useState } from 'react';
import { useRouter } from 'next/router';
import { Layout } from '@/components/Layout';
import { DocumentUpload } from '@/components/DocumentUpload';
import { useAuth } from '@/lib/auth';

export default function Dashboard() {
  const router = useRouter();
  const { isAuthenticated, isLoading } = useAuth();
  const [documents, setDocuments] = useState<Array<{ id: string; name: string; chunks: number }>>([]);

  if (isLoading) {
    return <Layout><div className="text-center py-8">Loading...</div></Layout>;
  }

  if (!isAuthenticated) {
    router.push('/');
    return null;
  }

  const handleUploadSuccess = (documentId: string, chunksStored: number) => {
    setDocuments([
      ...documents,
      { id: documentId, name: documentId.split('_')[2] || 'Document', chunks: chunksStored },
    ]);
  };

  return (
    <Layout>
      <div className="space-y-8">
        {/* Header */}
        <div>
          <h1 className="text-4xl font-bold mb-2">Dashboard</h1>
          <p className="text-gray-600">Upload documents and manage your legal analysis projects</p>
        </div>

        {/* Upload section */}
        <DocumentUpload onUploadSuccess={handleUploadSuccess} />

        {/* Recent documents */}
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-semibold mb-4">Recent Documents</h2>

          {documents.length === 0 ? (
            <p className="text-gray-500">No documents uploaded yet. Use the upload section above to get started.</p>
          ) : (
            <div className="space-y-3">
              {documents.map((doc) => (
                <div key={doc.id} className="border rounded p-4 flex justify-between items-center hover:bg-gray-50">
                  <div>
                    <p className="font-medium">{doc.name}</p>
                    <p className="text-sm text-gray-500">{doc.chunks} chunks</p>
                  </div>
                  <button
                    onClick={() => router.push('/chat')}
                    className="bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700"
                  >
                    Ask Questions
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Quick actions */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="bg-gradient-to-br from-blue-50 to-blue-100 rounded-lg p-6">
            <h3 className="font-semibold mb-2">💬 Start a Chat Session</h3>
            <p className="text-sm text-gray-700 mb-4">Ask questions about your uploaded documents</p>
            <button
              onClick={() => router.push('/chat')}
              className="bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700"
            >
              Go to Chat
            </button>
          </div>

          <div className="bg-gradient-to-br from-green-50 to-green-100 rounded-lg p-6">
            <h3 className="font-semibold mb-2">📊 View Analytics</h3>
            <p className="text-sm text-gray-700 mb-4">Monitor system performance and usage</p>
            <button className="bg-green-600 text-white px-4 py-2 rounded hover:bg-green-700">
              View Metrics
            </button>
          </div>
        </div>
      </div>
    </Layout>
  );
}
