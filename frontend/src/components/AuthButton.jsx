import { LogIn, LogOut, User } from 'lucide-react';
import { useAuthenticator } from '@aws-amplify/ui-react';
import { useAuth } from '../hooks/useAuth';

/**
 * Authentication button component
 * Shows sign in/out based on auth state
 */
export default function AuthButton({ compact = false }) {
  const { user, isAuthenticated, isLoading, isDemoMode, signOut } = useAuth();

  // Try to get Amplify authenticator (only works when wrapped in Authenticator.Provider)
  let amplifyAuth = null;
  try {
    amplifyAuth = useAuthenticator();
  } catch {
    // Not wrapped in Authenticator.Provider, that's ok for demo mode
  }

  if (isLoading) {
    return (
      <div className="h-9 w-20 bg-gray-100 rounded-lg animate-pulse" />
    );
  }

  // Demo mode indicator
  if (isDemoMode) {
    return (
      <div className={`flex items-center ${compact ? '' : 'space-x-2'}`}>
        <div className="flex items-center space-x-2 px-3 py-1.5 bg-yellow-100 text-yellow-800 rounded-lg text-sm">
          <User className="w-4 h-4" />
          {!compact && <span>Demo Mode</span>}
        </div>
      </div>
    );
  }

  if (isAuthenticated && user) {
    return (
      <div className="flex items-center space-x-3">
        {!compact && (
          <div className="flex items-center space-x-2 text-sm text-gray-600">
            <User className="w-4 h-4" />
            <span className="hidden lg:inline max-w-[150px] truncate">
              {user.username || user.email || 'User'}
            </span>
          </div>
        )}
        <button
          onClick={signOut}
          className="flex items-center space-x-2 px-3 py-1.5 text-sm font-medium text-gray-600 hover:text-gray-900 hover:bg-gray-100 rounded-lg transition-colors"
        >
          <LogOut className="w-4 h-4" />
          {!compact && <span>Sign Out</span>}
        </button>
      </div>
    );
  }

  // Not authenticated - show sign in
  const handleSignIn = () => {
    if (amplifyAuth?.toSignIn) {
      amplifyAuth.toSignIn();
    } else {
      // Redirect to Cognito hosted UI
      const domain = import.meta.env.VITE_COGNITO_DOMAIN;
      const clientId = import.meta.env.VITE_USER_POOL_CLIENT_ID;
      const redirectUri = encodeURIComponent(window.location.origin + '/');

      if (domain && clientId) {
        window.location.href = `https://${domain}/login?client_id=${clientId}&response_type=code&scope=email+openid+profile&redirect_uri=${redirectUri}`;
      } else {
        console.log('Cognito not configured, running in demo mode');
      }
    }
  };

  return (
    <button
      onClick={handleSignIn}
      className="flex items-center space-x-2 px-4 py-2 bg-primary-600 text-white text-sm font-medium rounded-lg hover:bg-primary-700 transition-colors"
    >
      <LogIn className="w-4 h-4" />
      {!compact && <span>Sign In</span>}
    </button>
  );
}
