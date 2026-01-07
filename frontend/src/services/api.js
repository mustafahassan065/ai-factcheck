import axios from 'axios';
import toast from 'react-hot-toast';

// Use relative URL
const API_BASE_URL = '';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 30000,
});

// SIMPLIFIED Request interceptor
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('access_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    
    // Log request for debugging
    console.log(`📤 API Request: ${config.method?.toUpperCase()} ${config.url}`);
    if (config.data) {
      console.log('📤 Request Data:', JSON.stringify(config.data, null, 2));
    }
    
    return config;
  },
  (error) => {
    console.error('❌ Request interceptor error:', error);
    return Promise.reject(error);
  }
);

// SIMPLIFIED Response interceptor
api.interceptors.response.use(
  (response) => {
    console.log(`✅ API Response: ${response.status} ${response.config.url}`);
    console.log('✅ Response Data Structure:', {
      status: response.data?.status,
      hasData: !!response.data?.data,
      dataKeys: response.data?.data ? Object.keys(response.data.data) : 'no data'
    });
    return response;
  },
  (error) => {
    console.error('❌ API Error:', {
      url: error.config?.url,
      method: error.config?.method,
      status: error.response?.status,
      message: error.message,
      responseData: error.response?.data
    });
    
    // Show error toast
    if (error.response?.status !== 401) {
      const message = error.response?.data?.detail || error.message || 'An error occurred';
      toast.error(message);
    }
    
    // Handle 401
    if (error.response?.status === 401 && window.location.pathname !== '/login') {
      localStorage.removeItem('access_token');
      localStorage.removeItem('user');
      window.location.href = '/login';
    }
    
    return Promise.reject(error);
  }
);

// Helper function to format data for submission
const formatFactCheckData = (data) => {
  console.log("🔧 Formatting factcheck data:", data);
  
  const formattedData = {
    title: data.title || null,
    source_type: data.source_type || 'article',
    input_text: data.input_text || "",
    input_url: data.input_url || null
  };
  
  console.log("✅ Formatted data:", formattedData);
  return formattedData;
};

// API Service functions
export const apiService = {
  // Health check
  healthCheck: () => api.get('/health'),
  testBackend: () => api.get('/api/v1/health'),
  testEndpoint: () => api.get('/api/v1/test'),
  
  // Authentication
  login: (formData) => {
    const params = new URLSearchParams();
    params.append('username', formData.get('username'));
    params.append('password', formData.get('password'));
    
    return api.post('/api/v1/auth/login', params, {
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
      },
    });
  },
  
  register: (userData) => api.post('/api/v1/auth/register', userData),
  
  getCurrentUser: () => api.get('/api/v1/auth/me'),
  
  logout: () => api.post('/api/v1/auth/logout'),
  
  // Fact Check - UPDATED with better error handling
  submitFactCheck: async (data) => {
    try {
      console.log("🚀 Starting factcheck submission...");
      console.log("📥 Original data:", data);
      
      const formattedData = formatFactCheckData(data);
      
      console.log("📤 Sending to backend:", formattedData);
      console.log("📤 Endpoint: /api/v1/factcheck/submit");
      
      const response = await api.post('/api/v1/factcheck/submit', formattedData);
      
      console.log("✅ Submission successful!");
      console.log("✅ Response:", response.data);
      
      return response;
    } catch (error) {
      console.error("❌ FactCheck submission failed!");
      console.error("❌ Error details:", {
        status: error.response?.status,
        data: error.response?.data,
        message: error.message,
        config: {
          url: error.config?.url,
          data: JSON.parse(error.config?.data || '{}')
        }
      });
      
      // Throw a more descriptive error
      const enhancedError = new Error(error.message);
      enhancedError.response = error.response;
      enhancedError.config = error.config;
      throw enhancedError;
    }
  },
  
  // Debug submission endpoint
  debugSubmit: (data) => {
    console.log("🔍 Debug submission test:", data);
    return api.post('/api/v1/factcheck/debug-test', data);
  },
  
  getFactCheckResult: (id) => {
    console.log(`📤 Fetching factcheck result for ID: ${id}`);
    return api.get(`/api/v1/factcheck/results/${id}`);
  },
  
  getFactCheckStatus: (id) => api.get(`/api/v1/factcheck/status/${id}`),
  
  getFactCheckHistory: (params) => api.get('/api/v1/factcheck/history', { params }),
  
  // Debug endpoint
  debugFactCheck: (id) => api.get(`/api/v1/factcheck/debug/${id}`),
  
  // Health checks
  getNlpHealth: () => api.get('/api/v1/factcheck/health/nlp'),
  getApiStatus: () => api.get('/api/v1/factcheck/api-status'),
  getVerificationDetails: (id) => api.get(`/api/v1/factcheck/verification-details/${id}`),
  
  // Reports
  generateReport: (id, format) => api.post(`/api/v1/reports/generate/${id}`, { format }),
  downloadReport: (id) => api.get(`/api/v1/reports/download/${id}`, { responseType: 'blob' }),
  
  // Test endpoint
  createSampleData: () => api.post('/api/v1/factcheck/test/create-sample'),
};

// Add a test function to debug the submission
export const testSubmission = async () => {
  const testData = {
    title: "Test URL Submission",
    input_text: "",
    input_url: "https://www.bbc.com/news",
    source_type: "news_website"
  };
  
  console.log("🧪 Testing submission with:", testData);
  
  try {
    const response = await apiService.submitFactCheck(testData);
    console.log("✅ Test submission successful:", response.data);
    return response;
  } catch (error) {
    console.error("❌ Test submission failed:", error);
    throw error;
  }
};

export default api;