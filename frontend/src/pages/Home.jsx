import { useState, useEffect } from 'react';
import { Search, CheckCircle, AlertCircle, Loader,User } from 'lucide-react';
import { apiService } from '../services/api';

export default function Home() {
  const [user, setUser] = useState(null);
  const [text, setText] = useState('');
  const [url, setUrl] = useState('');
  const [loading, setLoading] = useState(false);
  const [backendStatus, setBackendStatus] = useState('checking');
  const [result, setResult] = useState(null);
  const [activeTab, setActiveTab] = useState('text');
  const [nlpHealth, setNlpHealth] = useState(null);
  

    // Add this useEffect at the beginning of component
  useEffect(() => {
    const userData = localStorage.getItem('user');
    if (userData) {
      setUser(JSON.parse(userData));
    }
  }, []);

  useEffect(() => {
    checkBackendConnection();
  }, []);
  

  const checkBackendConnection = async () => {
    try {
      const response = await apiService.testBackend();
      setBackendStatus('connected');
    } catch (error) {
      setBackendStatus('disconnected');
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (!text && !url) {
      alert('Please enter text or URL');
      return;
    }

    setLoading(true);
    setResult(null);

    try {
      const data = {
        text: text,
        url: url || null,
      };

      const response = await apiService.testEndpoint();
      console.log('Backend response:', response.data);

      setResult({
        status: 'success',
        message: 'Backend is working! Submit functionality will be added in next step.',
        data: response.data
      });

    } catch (error) {
      console.error('Error:', error);
      setResult({
        status: 'error',
        message: error.response?.data?.message || 'Failed to connect to backend',
      });
    } finally {
      setLoading(false);
    }
  };
  const createSampleData = async () => {
  try {
    const response = await apiService.createSampleData();
    toast.success(response.data.message);
    // Refresh the page or fetch new data
    window.location.reload();
  } catch (error) {
    toast.error('Failed to create sample data');
  }
};


// useEffect(() => {
// checkNlpHealth();
// }, []);

// const checkNlpHealth = async () => {
//   try {
//     const response = await apiService.getNlpHealth();
//     setNlpHealth(response.data);
//   } catch (error) {
//     console.error('Error checking NLP health:', error);
//   }
// };



  return (
    <div className="min-h-screen bg-gray-50 p-4 md:p-8">
      
      <div className="max-w-6xl mx-auto">
        
        {/* Welcome Section with User Info */}
        <div className="mb-8">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl md:text-4xl font-bold text-gray-900">
                Welcome back{user?.full_name ? `, ${user.full_name}` : ''}!
              </h1>
              <p className="text-gray-600 mt-2">
                Verify news articles and social media posts for factual accuracy.
              </p>
            </div>
            {user && (
              <div className="flex items-center bg-white px-4 py-2 rounded-lg shadow-sm">
                <div className="w-8 h-8 bg-blue-100 rounded-full flex items-center justify-center mr-3">
                  <User className="w-5 h-5 text-blue-600" />
                </div>
                <div>
                  <p className="font-medium text-sm">{user.username}</p>
                  <p className="text-xs text-gray-500">{user.role}</p>
                </div>
              </div>
            )}
          </div>
        {/* Header */}
        <header className="mb-8">
          <h1 className="text-3xl md:text-4xl font-bold text-gray-900">
            AI FactCheck
          </h1>
          <p className="text-gray-600 mt-2">
            Verify the authenticity of news articles and social media posts
          </p>
          
          {/* Backend Status */}
          
        </header>
        
        

        {/* Main Content */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          {/* Left Column: Input Form */}
          <div className="bg-white rounded-xl shadow-md p-6">
            <h2 className="text-xl font-semibold text-gray-900 mb-6">
              Submit for Verification
            </h2>

            {/* Tabs */}
            

            {/* Form */}
            
            


            {/* Instructions */}
            <div className="mt-8 p-4 bg-blue-50 rounded-lg">
              <h3 className="font-medium text-blue-800 mb-2">How it works:</h3>
              <ul className="text-sm text-blue-700 space-y-1">
                <li>1. Paste text or enter URL of content to verify</li>
                <li>2. AI extracts factual claims from the content</li>
                <li>3. System checks claims against trusted sources</li>
                <li>4. Get detailed report with truth scores</li>
              </ul>
            </div>
          </div>

          {/* Right Column: Results/Info */}
          <div className="bg-white rounded-xl shadow-md p-6">
            <h2 className="text-xl font-semibold text-gray-900 mb-6">
              {result ? 'Results' : 'System Information'}
            </h2>

            {result ? (
              <div className={`p-4 rounded-lg ${
                result.status === 'success' ? 'bg-green-50' : 'bg-red-50'
              }`}>
                <div className="flex items-start">
                  {result.status === 'success' ? (
                    <CheckCircle className="w-5 h-5 text-green-600 mt-0.5 mr-3" />
                  ) : (
                    <AlertCircle className="w-5 h-5 text-red-600 mt-0.5 mr-3" />
                  )}
                  <div>
                    <h3 className={`font-medium ${
                      result.status === 'success' ? 'text-green-800' : 'text-red-800'
                    }`}>
                      {result.status === 'success' ? 'Success' : 'Error'}
                    </h3>
                    <p className={`mt-1 ${
                      result.status === 'success' ? 'text-green-700' : 'text-red-700'
                    }`}>
                      {result.message}
                    </p>
                    {result.data && (
                      <pre className="mt-3 text-xs bg-white p-2 rounded border overflow-auto">
                        {JSON.stringify(result.data, null, 2)}
                      </pre>
                    )}
                  </div>
                </div>
              </div>
            ) : (
              <div className="space-y-6">
                {/* Stats */}
                <div className="grid grid-cols-2 gap-4">
                  <div className="bg-gray-50 p-4 rounded-lg">
                    <p className="text-sm text-gray-600">Accuracy Rate</p>
                    <p className="text-2xl font-bold text-gray-900">85%+</p>
                  </div>
                  <div className="bg-gray-50 p-4 rounded-lg">
                    <p className="text-sm text-gray-600">Processing Time</p>
                    <p className="text-2xl font-bold text-gray-900">&lt; 10s</p>
                  </div>
                </div>

                {/* Features */}
                <div>
                  <h3 className="font-medium text-gray-900 mb-3">Features:</h3>
                  <ul className="space-y-2">
                    <li className="flex items-center text-gray-700">
                      <CheckCircle className="w-4 h-4 text-green-500 mr-2" />
                      Real-time news verification
                    </li>
                    <li className="flex items-center text-gray-700">
                      <CheckCircle className="w-4 h-4 text-green-500 mr-2" />
                      Multiple trusted sources
                    </li>
                    <li className="flex items-center text-gray-700">
                      <CheckCircle className="w-4 h-4 text-green-500 mr-2" />
                      Detailed PDF reports
                    </li>
                    <li className="flex items-center text-gray-700">
                      <CheckCircle className="w-4 h-4 text-green-500 mr-2" />
                      History tracking
                    </li>
                  </ul>
                </div>

                {/* API Status */}
                
              </div>
            )}

            {/* Connection Info */}
            
          </div>
        </div>

        {/* Footer */}
        <footer className="mt-8 text-center text-gray-500 text-sm">
          <p>AI FactCheck System - Version {import.meta.env.VITE_APP_VERSION}</p>
          <p className="mt-1">Backend: FastAPI | Frontend: React + Vite | Database: SQLite</p>
        </footer>
      </div>
    </div>
    </div>
  );
}