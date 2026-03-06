import { useState, useEffect, useCallback } from 'react';
import { getCurrentUser, signOut, fetchAuthSession } from 'aws-amplify/auth';

/**
 * Custom hook for managing authentication state
 */
export function useAuth() {
  const [user, setUser] = useState(null);
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);

  // Check if running in demo mode (no Cognito configured)
  const isDemoMode = !import.meta.env.VITE_USER_POOL_ID ||
    import.meta.env.VITE_USER_POOL_ID.includes('XXXXXXXXX');

  const checkAuthStatus = useCallback(async () => {
    // In demo mode, simulate authenticated state
    if (isDemoMode) {
      setUser({ username: 'demo-user', email: 'demo@example.com' });
      setIsAuthenticated(true);
      setIsLoading(false);
      return;
    }

    try {
      const currentUser = await getCurrentUser();
      setUser(currentUser);
      setIsAuthenticated(true);
      setError(null);
    } catch (err) {
      setUser(null);
      setIsAuthenticated(false);
      // Only set error if it's not a "not signed in" error
      if (err.name !== 'UserUnAuthenticatedException') {
        setError(err);
      }
    } finally {
      setIsLoading(false);
    }
  }, [isDemoMode]);

  useEffect(() => {
    checkAuthStatus();
  }, [checkAuthStatus]);

  const getAuthToken = useCallback(async () => {
    if (isDemoMode) {
      return null; // API will use demo-user fallback
    }

    try {
      const session = await fetchAuthSession();
      return session.tokens?.idToken?.toString() || null;
    } catch (err) {
      console.error('Error getting auth token:', err);
      return null;
    }
  }, [isDemoMode]);

  const handleSignOut = useCallback(async () => {
    if (isDemoMode) {
      // In demo mode, just refresh the page
      window.location.href = '/';
      return;
    }

    try {
      await signOut();
      setUser(null);
      setIsAuthenticated(false);
    } catch (err) {
      console.error('Error signing out:', err);
      setError(err);
    }
  }, [isDemoMode]);

  return {
    user,
    isAuthenticated,
    isLoading,
    error,
    isDemoMode,
    signOut: handleSignOut,
    getAuthToken,
    refreshAuth: checkAuthStatus,
  };
}

export default useAuth;
