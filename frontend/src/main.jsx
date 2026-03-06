import React from 'react'
import ReactDOM from 'react-dom/client'
import { Amplify } from 'aws-amplify'
import App from './App'
import awsConfig from './config/aws-config'
import './index.css'

// Configure Amplify with Cognito settings
// Only configure if we have valid pool IDs (not placeholders)
const userPoolId = awsConfig.Auth?.Cognito?.userPoolId;
if (userPoolId && !userPoolId.includes('XXXXXXXXX')) {
  Amplify.configure(awsConfig);
} else {
  console.log('Running in demo mode - Cognito not configured');
}

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
)
