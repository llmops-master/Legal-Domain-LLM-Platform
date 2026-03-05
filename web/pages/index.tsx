/**
 * Login/home page.
 */

import { useState } from 'react';
import { useRouter } from 'next/router';
import { useAuth } from '@/lib/auth';
import { Layout } from '@/components/Layout';

export default function Home() {
  const router = useRouter();
  const { isAuthenticated, login, isLoading } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  if (isLoading) {
    return <Layout><div className="text-center py-8">Loading...</div></Layout>;
  }

  if (isAuthenticated) {
    router.push('/dashboard');
    return null;
  }

  const handleLogin = async () => {
    setError('');
    setSubmitting(true);

    try {
      await login(email, password);
      router.push('/dashboard');
    } catch (err: any) {
      setError(err.message || 'Login failed');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Layout>
      <div className="max-w-md mx-auto mt-12">
        <div className="bg-white rounded-lg shadow p-8">
          <h1 className="text-3xl font-bold mb-8 text-center">Legal LLM Platform</h1>

          {error && <div className="bg-red-100 text-red-700 p-4 rounded mb-4">{error}</div>}

          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium mb-2">Email</label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full border rounded px-3 py-2"
                placeholder="your.email@firm.com"
              />
            </div>

            <div>
              <label className="block text-sm font-medium mb-2">Password</label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                onKeyPress={(e) => e.key === 'Enter' && !submitting && handleLogin()}
                className="w-full border rounded px-3 py-2"
              />
            </div>

            <button
              onClick={handleLogin}
              disabled={submitting || !email || !password}
              className="w-full bg-blue-600 text-white py-2 px-4 rounded hover:bg-blue-700 disabled:bg-gray-400"
            >
              {submitting ? 'Signing in...' : 'Sign In'}
            </button>
          </div>

          <p className="text-sm text-gray-500 mt-6">
            Demo: Use any email/password. For production, integrate OAuth2/SAML/OIDC.
          </p>
        </div>
      </div>
    </Layout>
  );
}
