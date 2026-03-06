/**
 * AWS Configuration for Pothole Detection Frontend
 *
 * For local development, update these values with your deployed stack outputs.
 * In production, these should be injected via environment variables or fetched from SSM.
 */

const awsConfig = {
  // Cognito Configuration
  Auth: {
    Cognito: {
      userPoolId: import.meta.env.VITE_USER_POOL_ID || 'us-east-1_XXXXXXXXX',
      userPoolClientId: import.meta.env.VITE_USER_POOL_CLIENT_ID || 'xxxxxxxxxxxxxxxxxxxxxxxxxx',
      loginWith: {
        oauth: {
          domain: import.meta.env.VITE_COGNITO_DOMAIN || 'pothole-detection-dev-123456789012.auth.us-east-1.amazoncognito.com',
          scopes: ['email', 'openid', 'profile'],
          redirectSignIn: [import.meta.env.VITE_REDIRECT_SIGNIN || 'http://localhost:5173/'],
          redirectSignOut: [import.meta.env.VITE_REDIRECT_SIGNOUT || 'http://localhost:5173/'],
          responseType: 'code',
        },
      },
    },
  },
};

// API Configuration
export const apiConfig = {
  endpoint: import.meta.env.VITE_API_ENDPOINT || 'http://localhost:3000',
  region: import.meta.env.VITE_AWS_REGION || 'us-east-1',
};

// S3 Configuration (for direct uploads)
export const s3Config = {
  bucket: import.meta.env.VITE_S3_BUCKET || 'pothole-detection-dev',
  region: import.meta.env.VITE_AWS_REGION || 'us-east-1',
};

export default awsConfig;
