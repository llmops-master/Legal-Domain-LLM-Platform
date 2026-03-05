/**
 * Chat page for querying documents via RAG.
 */

import { useRouter } from 'next/router';
import { Layout } from '@/components/Layout';
import { ChatInterface } from '@/components/ChatInterface';
import { useAuth } from '@/lib/auth';

export default function ChatPage() {
  const router = useRouter();
  const { isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return <Layout><div className="text-center py-8">Loading...</div></Layout>;
  }

  if (!isAuthenticated) {
    router.push('/');
    return null;
  }

  return (
    <Layout>
      <div className="space-y-6">
        <div>
          <h1 className="text-4xl font-bold mb-2">Legal Assistant</h1>
          <p className="text-gray-600">Ask questions about your uploaded documents. Responses are cited from your document library.</p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Chat interface (main) */}
          <div className="lg:col-span-2 h-96 lg:h-screen">
            <ChatInterface />
          </div>

          {/* Info sidebar */}
          <div className="space-y-4">
            <div className="bg-blue-50 rounded-lg p-4">
              <h3 className="font-semibold text-blue-900 mb-2">💡 Tips</h3>
              <ul className="text-sm text-blue-800 space-y-2">
                <li>• Ask specific questions about contract clauses</li>
                <li>• Use jurisdictions to filter relevant documents</li>
                <li>• Citations show which documents answered your question</li>
                <li>• Provide feedback to improve responses</li>
              </ul>
            </div>

            <div className="bg-white rounded-lg shadow p-4">
              <h3 className="font-semibold mb-3">Example Questions</h3>
              <div className="space-y-2 text-sm">
                <button className="w-full text-left p-2 hover:bg-gray-100 rounded text-blue-600">
                  What are the confidentiality obligations?
                </button>
                <button className="w-full text-left p-2 hover:bg-gray-100 rounded text-blue-600">
                  What is the term of the agreement?
                </button>
                <button className="w-full text-left p-2 hover:bg-gray-100 rounded text-blue-600">
                  Which clauses apply to indemnification?
                </button>
              </div>
            </div>

            <div className="bg-yellow-50 rounded-lg p-4">
              <h3 className="font-semibold text-yellow-900 mb-2">⚠️ Disclaimer</h3>
              <p className="text-xs text-yellow-800">
                This tool provides information based on documents you uploaded. Always consult with a qualified attorney for legal advice.
              </p>
            </div>
          </div>
        </div>
      </div>
    </Layout>
  );
}
