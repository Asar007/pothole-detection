import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { Authenticator } from '@aws-amplify/ui-react'
import '@aws-amplify/ui-react/styles.css'

import Layout from './components/Layout'
import Home from './pages/Home'
import Dashboard from './pages/Dashboard'
import UploadDetail from './pages/UploadDetail'
import { useAuth } from './hooks/useAuth'

// Protected route wrapper
function ProtectedRoute({ children }) {
  const { isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    );
  }

  // In demo mode (no Cognito configured), allow access
  if (!isAuthenticated && import.meta.env.VITE_USER_POOL_ID?.includes('XXXXXXXXX')) {
    return children;
  }

  if (!isAuthenticated) {
    return <Navigate to="/" replace />;
  }

  return children;
}

// Main App with routing
function AppRoutes() {
  return (
    <BrowserRouter>
      <Layout>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route
            path="/dashboard"
            element={
              <ProtectedRoute>
                <Dashboard />
              </ProtectedRoute>
            }
          />
          <Route
            path="/uploads/:uploadId"
            element={
              <ProtectedRoute>
                <UploadDetail />
              </ProtectedRoute>
            }
          />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </Layout>
    </BrowserRouter>
  );
}

// Check if Cognito is configured
const isCognitoConfigured = !import.meta.env.VITE_USER_POOL_ID?.includes('XXXXXXXXX') &&
  import.meta.env.VITE_USER_POOL_ID;

function App() {
  // If Cognito is not configured, run in demo mode
  if (!isCognitoConfigured) {
    return <AppRoutes />;
  }

  // With Cognito configured, wrap in Authenticator
  return (
    <Authenticator.Provider>
      <AppRoutes />
    </Authenticator.Provider>
  );
}

export default App
