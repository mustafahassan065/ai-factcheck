import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Search, Link as LinkIcon, FileText, AlertCircle, CheckCircle, Clock, Loader, ExternalLink } from 'lucide-react';
import { apiService } from '../services/api';
import toast from 'react-hot-toast';

export default function FactCheck() {
  const navigate = useNavigate();
  const [activeTab, setActiveTab] = useState('text');
  const [formData, setFormData] = useState({
    title: '',
    input_text: '',
    input_url: '',
    source_type: 'article'
  });
  const [loading, setLoading] = useState(false);
  const [errors, setErrors] = useState({});
  const [recentSubmissions, setRecentSubmissions] = useState([]);
  const [processingSteps, setProcessingSteps] = useState([]);
  const [processingId, setProcessingId] = useState(null);
  const [urlPreview, setUrlPreview] = useState(null);

  // Fetch recent submissions
  useEffect(() => {
    fetchRecentSubmissions();
  }, []);

  const fetchRecentSubmissions = async () => {
    try {
      const response = await apiService.getFactCheckHistory({ limit: 5 });
      setRecentSubmissions(response.data.data.factchecks || []);
    } catch (error) {
      console.error('Error fetching submissions:', error);
    }
  };

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({
      ...prev,
      [name]: value
    }));
    
    // Clear error when user starts typing
    if (errors[name]) {
      setErrors(prev => ({
        ...prev,
        [name]: ''
      }));
    }
    
    // If URL changes, clear preview
    if (name === 'input_url') {
      setUrlPreview(null);
    }
  };

  const validateForm = () => {
    const newErrors = {};
    
    if (activeTab === 'text' && !formData.input_text.trim()) {
      newErrors.input_text = 'Text is required';
    } else if (activeTab === 'text' && formData.input_text.trim().length > 5000) {
      newErrors.input_text = 'Text cannot exceed 5000 characters';
    }
    
    if (activeTab === 'url' && !formData.input_url.trim()) {
      newErrors.input_url = 'URL is required';
    } else if (activeTab === 'url' && formData.input_url.trim()) {
      try {
        const url = new URL(formData.input_url.trim());
        if (!url.protocol.startsWith('http')) {
          newErrors.input_url = 'URL must start with http:// or https://';
        }
      } catch {
        newErrors.input_url = 'Please enter a valid URL (e.g., https://example.com)';
      }
    }
    
    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (!validateForm()) {
      return;
    }
    
    setLoading(true);
    
    try {
      // Prepare the data correctly
      const submissionData = {
        title: formData.title || undefined,
        source_type: formData.source_type,
        input_text: activeTab === 'url' ? "" : formData.input_text,
        input_url: activeTab === 'url' ? formData.input_url : null
      };
      
      console.log("📤 Submitting factcheck data:", submissionData);
      
      const response = await apiService.submitFactCheck(submissionData);
      console.log("✅ Submission response:", response.data);
      
      const { factcheck_id } = response.data.data;
      
      toast.success(`${activeTab === 'url' ? 'URL' : 'Text'} submitted successfully! Processing...`);
      setProcessingId(factcheck_id);
      
      // Start polling for results
      pollForResults(factcheck_id);
      
    } catch (error) {
      console.error('Submission error:', error);
      console.error('Error details:', {
        message: error.message,
        status: error.response?.status,
        data: error.response?.data,
        config: error.response?.config
      });
      
      let errorMsg = 'Submission failed. Please try again.';
      
      if (error.response?.data?.detail) {
        if (typeof error.response.data.detail === 'string') {
          errorMsg = error.response.data.detail;
        } else if (Array.isArray(error.response.data.detail)) {
          errorMsg = error.response.data.detail.map(err => err.msg || err).join(', ');
        } else if (typeof error.response.data.detail === 'object') {
          errorMsg = JSON.stringify(error.response.data.detail);
        }
      } else if (error.response?.data?.message) {
        errorMsg = error.response.data.message;
      }
      
      toast.error(errorMsg);
      setErrors({ general: errorMsg });
    } finally {
      setLoading(false);
    }
  };

  const pollForResults = async (factcheckId) => {
    let attempts = 0;
    const maxAttempts = 120;
    
    const steps = activeTab === 'url' ? [
      "Submitted URL for processing...",
      "Fetching article content...",
      "Extracting text from webpage...",
      "Analyzing sentences...",
      "Identifying factual claims...",
      "Verifying against sources...",
      "Generating report..."
    ] : [
      "Submitted for processing...",
      "Analyzing text content...",
      "Identifying factual claims...",
      "Verifying against sources...",
      "Generating report..."
    ];
    
    const poll = async () => {
      try {
        const statusResponse = await apiService.getFactCheckStatus(factcheckId);
        const { status } = statusResponse.data.data;
        
        const stepIndex = Math.min(Math.floor(attempts / 20), steps.length - 1);
        setProcessingSteps(steps.slice(0, stepIndex + 1));
        
        if (status === 'completed') {
          toast.success('Fact check completed!');
          navigate(`/results/${factcheckId}`);
          return true;
        } else if (status === 'failed') {
          toast.error('Fact check processing failed');
          setProcessingId(null);
          setProcessingSteps([]);
          return true;
        }
        
        attempts++;
        if (attempts >= maxAttempts) {
          toast.error('Processing timeout. Please check results later.');
          setProcessingId(null);
          setProcessingSteps([]);
          return true;
        }
        
        setTimeout(poll, 500);
      } catch (error) {
        console.error('Polling error:', error);
        toast.error('Error checking status');
        setProcessingId(null);
        setProcessingSteps([]);
      }
    };
    
    setTimeout(poll, 500);
  };

  const handleTestSubmission = async () => {
    const testText = `COVID-19 vaccines have been shown to reduce the risk of severe illness and death. According to the CDC, vaccinated individuals are 5 times less likely to get infected and 10 times less likely to die from COVID-19 compared to unvaccinated individuals. The vaccines were developed in record time but underwent rigorous testing. As of 2023, over 13 billion doses have been administered worldwide.`;
    
    setFormData({
      title: 'COVID-19 Vaccine Effectiveness',
      input_text: testText,
      input_url: '',
      source_type: 'health_article'
    });
    setActiveTab('text');
    toast.success('Loaded example text!');
  };

  const handleTestURL = async () => {
    setFormData({
      title: '',
      input_text: '',
      input_url: 'https://www.bbc.com/news/world-us-canada-67868150',
      source_type: 'news_website'
    });
    setActiveTab('url');
    toast.success('Loaded example URL!');
  };

  const previewURL = async () => {
    if (!formData.input_url.trim()) {
      toast.error('Please enter a URL first');
      return;
    }
    
    try {
      new URL(formData.input_url);
      setUrlPreview({
        url: formData.input_url,
        loading: true,
        error: null
      });
      
      toast.loading('Checking URL...', { id: 'url-preview' });
      
      setTimeout(() => {
        toast.dismiss('url-preview');
        setUrlPreview({
          url: formData.input_url,
          loading: false,
          preview: `URL ready for fact-checking. This will fetch content from ${formData.input_url}`
        });
        toast.success('URL is valid and ready for submission!');
      }, 1000);
      
    } catch (error) {
      toast.error('Invalid URL format');
      setErrors(prev => ({
        ...prev,
        input_url: 'Please enter a valid URL'
      }));
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'completed': return 'bg-green-100 text-green-800';
      case 'processing': return 'bg-blue-100 text-blue-800';
      case 'failed': return 'bg-red-100 text-red-800';
      default: return 'bg-yellow-100 text-yellow-800';
    }
  };

  const getStatusIcon = (status) => {
    switch (status) {
      case 'completed': return <CheckCircle className="w-4 h-4" />;
      case 'processing': return <Clock className="w-4 h-4" />;
      case 'failed': return <AlertCircle className="w-4 h-4" />;
      default: return <Clock className="w-4 h-4" />;
    }
  };

  return (
    <div className="max-w-6xl mx-auto">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900">New Fact Check</h1>
        <p className="text-gray-600 mt-2">
          Submit text or URL to verify factual claims
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Main Form - 2 columns */}
        <div className="lg:col-span-2">
          <div className="bg-white rounded-xl shadow-md p-6">
            {processingId ? (
              <div className="text-center py-12">
                <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
                <h3 className="text-xl font-semibold text-gray-900 mb-2">
                  {activeTab === 'url' ? 'Processing URL Content' : 'Processing Your Request'}
                </h3>
                
                {processingSteps.length > 0 && (
                  <div className="mt-6 max-w-md mx-auto">
                    <div className="space-y-3">
                      {processingSteps.map((step, index) => (
                        <div key={index} className="flex items-center">
                          <div className="w-6 h-6 rounded-full bg-green-100 flex items-center justify-center mr-3">
                            <CheckCircle className="w-4 h-4 text-green-600" />
                          </div>
                          <span className="text-gray-700">{step}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
                
                <p className="text-sm text-gray-500 mt-6">Request ID: {processingId}</p>
                <div className="mt-6 flex justify-center space-x-4">
                  <button
                    onClick={() => navigate(`/results/${processingId}`)}
                    className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
                  >
                    Check Results
                  </button>
                  <button
                    onClick={() => {
                      setProcessingId(null);
                      setProcessingSteps([]);
                    }}
                    className="px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50"
                  >
                    New Submission
                  </button>
                </div>
              </div>
            ) : (
              <>
                <h2 className="text-xl font-semibold text-gray-900 mb-6">Submit Content</h2>

                {errors.general && (
                  <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-md flex items-center">
                    <AlertCircle className="h-5 w-5 text-red-400 mr-2" />
                    <span className="text-sm text-red-600">{errors.general}</span>
                  </div>
                )}

                {/* Tabs */}
                <div className="flex border-b border-gray-200 mb-6">
                  <button
                    className={`flex items-center px-4 py-2 font-medium ${
                      activeTab === 'text'
                        ? 'text-blue-600 border-b-2 border-blue-600'
                        : 'text-gray-500 hover:text-gray-700'
                    }`}
                    onClick={() => setActiveTab('text')}
                  >
                    <FileText className="w-4 h-4 mr-2" />
                    Text Input
                  </button>
                  <button
                    className={`flex items-center px-4 py-2 font-medium ${
                      activeTab === 'url'
                        ? 'text-blue-600 border-b-2 border-blue-600'
                        : 'text-gray-500 hover:text-gray-700'
                    }`}
                    onClick={() => setActiveTab('url')}
                  >
                    <LinkIcon className="w-4 h-4 mr-2" />
                    URL Input
                  </button>
                </div>

                {/* Form */}
                <form onSubmit={handleSubmit}>
                  {/* Title (optional) */}
                  <div className="mb-6">
                    <label htmlFor="title" className="block text-sm font-medium text-gray-700 mb-2">
                      Title (Optional)
                    </label>
                    <input
                      type="text"
                      id="title"
                      name="title"
                      value={formData.title}
                      onChange={handleChange}
                      placeholder={activeTab === 'url' ? "e.g., News Article Analysis" : "e.g., Article Analysis"}
                      className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    />
                  </div>

                  {/* Source Type */}
                  <div className="mb-6">
                    <label htmlFor="source_type" className="block text-sm font-medium text-gray-700 mb-2">
                      Content Type
                    </label>
                    <select
                      id="source_type"
                      name="source_type"
                      value={formData.source_type}
                      onChange={handleChange}
                      className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    >
                      <option value="article">News Article</option>
                      <option value="news_website">News Website</option>
                      <option value="social_media">Social Media Post</option>
                      <option value="blog">Blog Post</option>
                      <option value="academic">Academic Paper</option>
                      <option value="government">Government Document</option>
                      <option value="health_article">Health Article</option>
                      <option value="other">Other</option>
                    </select>
                  </div>

                  {/* Text Input */}
                  {activeTab === 'text' && (
                    <div className="mb-6">
                      <label htmlFor="input_text" className="block text-sm font-medium text-gray-700 mb-2">
                        Paste Article Text *
                      </label>
                      <textarea
                        id="input_text"
                        name="input_text"
                        rows="12"
                        value={formData.input_text}
                        onChange={handleChange}
                        placeholder="Paste the full text of the article or post you want to verify..."
                        className={`w-full px-3 py-2 border ${
                          errors.input_text ? 'border-red-300' : 'border-gray-300'
                        } rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent resize-none`}
                      />
                      {errors.input_text && (
                        <p className="mt-1 text-sm text-red-600">{errors.input_text}</p>
                      )}
                      <div className="flex justify-between items-center mt-2">
                        <span className="text-sm text-gray-500">
                          {formData.input_text.length}/5000 characters
                        </span>
                        <button
                          type="button"
                          onClick={handleTestSubmission}
                          className="text-sm text-blue-600 hover:text-blue-800"
                        >
                          Load Example
                        </button>
                      </div>
                    </div>
                  )}

                  {/* URL Input */}
                  {activeTab === 'url' && (
                    <div className="mb-6">
                      <label htmlFor="input_url" className="block text-sm font-medium text-gray-700 mb-2">
                        Enter Article URL *
                      </label>
                      <div className="flex gap-2 mb-2">
                        <input
                          type="url"
                          id="input_url"
                          name="input_url"
                          value={formData.input_url}
                          onChange={handleChange}
                          placeholder="https://example.com/news-article"
                          className={`flex-1 px-3 py-2 border ${
                            errors.input_url ? 'border-red-300' : 'border-gray-300'
                          } rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent`}
                        />
                        <button
                          type="button"
                          onClick={previewURL}
                          disabled={!formData.input_url.trim()}
                          className="px-4 py-2 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200 disabled:opacity-50 disabled:cursor-not-allowed"
                        >
                          Preview
                        </button>
                      </div>
                      {errors.input_url && (
                        <p className="mt-1 text-sm text-red-600">{errors.input_url}</p>
                      )}
                      
                      {urlPreview && (
                        <div className="mt-3 p-3 bg-blue-50 border border-blue-200 rounded-lg">
                          {urlPreview.loading ? (
                            <div className="flex items-center">
                              <Loader className="w-4 h-4 animate-spin mr-2" />
                              <span className="text-sm">Checking URL...</span>
                            </div>
                          ) : urlPreview.error ? (
                            <div className="flex items-center text-red-600">
                              <AlertCircle className="w-4 h-4 mr-2" />
                              <span className="text-sm">{urlPreview.error}</span>
                            </div>
                          ) : (
                            <div>
                              <div className="flex items-center text-blue-700 mb-1">
                                <ExternalLink className="w-4 h-4 mr-2" />
                                <span className="text-sm font-medium">URL Ready</span>
                              </div>
                              <p className="text-sm text-blue-600">{urlPreview.preview}</p>
                              <a
                                href={urlPreview.url}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="text-xs text-blue-500 hover:text-blue-700 mt-1 inline-flex items-center"
                              >
                                Open link <ExternalLink className="w-3 h-3 ml-1" />
                              </a>
                            </div>
                          )}
                        </div>
                      )}
                      
                      <div className="flex justify-between items-center mt-2">
                        <span className="text-sm text-gray-500">
                          Supports news websites, blogs, and articles
                        </span>
                        <button
                          type="button"
                          onClick={handleTestURL}
                          className="text-sm text-blue-600 hover:text-blue-800"
                        >
                          Test URL
                        </button>
                      </div>
                    </div>
                  )}

                  {/* Submit Button */}
                  <div className="mt-8">
                    <button
                      type="submit"
                      disabled={loading}
                      className="w-full flex justify-center items-center px-4 py-3 bg-blue-600 text-white font-medium rounded-lg hover:bg-blue-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                    >
                      {loading ? (
                        <>
                          <Loader className="w-5 h-5 mr-2 animate-spin" />
                          {activeTab === 'url' ? 'Submitting URL...' : 'Submitting...'}
                        </>
                      ) : (
                        <>
                          <Search className="w-5 h-5 mr-2" />
                          {activeTab === 'url' ? 'Submit URL for Fact Check' : 'Submit for Fact Check'}
                        </>
                      )}
                    </button>
                    <p className="text-xs text-gray-500 text-center mt-2">
                      {activeTab === 'url' 
                        ? 'The article content will be fetched and analyzed automatically'
                        : 'Your text will be analyzed for factual claims'}
                    </p>
                  </div>
                </form>
              </>
            )}
          </div>
        </div>

        {/* Sidebar - 1 column */}
        <div className="space-y-8">
          {/* Instructions */}
          <div className="bg-white rounded-xl shadow-md p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">
              <Search className="w-5 h-5 inline mr-2" />
              How It Works
            </h3>
            <ul className="space-y-3 text-sm text-gray-600">
              <li className="flex items-start">
                <div className="bg-blue-100 text-blue-600 rounded-full w-6 h-6 flex items-center justify-center mr-3 flex-shrink-0">
                  1
                </div>
                <span>Submit text or URL of content to verify</span>
              </li>
              <li className="flex items-start">
                <div className="bg-blue-100 text-blue-600 rounded-full w-6 h-6 flex items-center justify-center mr-3 flex-shrink-0">
                  2
                </div>
                <span>AI extracts factual claims from content</span>
              </li>
              <li className="flex items-start">
                <div className="bg-blue-100 text-blue-600 rounded-full w-6 h-6 flex items-center justify-center mr-3 flex-shrink-0">
                  3
                </div>
                <span>Claims are verified against trusted sources</span>
              </li>
              <li className="flex items-start">
                <div className="bg-blue-100 text-blue-600 rounded-full w-6 h-6 flex items-center justify-center mr-3 flex-shrink-0">
                  4
                </div>
                <span>Get detailed report with truth scores</span>
              </li>
            </ul>
            
            <div className="mt-6 p-4 bg-blue-50 rounded-lg">
              <h4 className="font-medium text-blue-800 mb-2">Tips:</h4>
              <ul className="text-sm text-blue-700 space-y-1">
                <li>• Include complete articles for best results</li>
                <li>• For URLs, use news/article websites</li>
                <li>• Processing typically takes 10-30 seconds</li>
                <li>• Results are saved to your history</li>
              </ul>
            </div>
          </div>

          {/* Recent Submissions */}
          <div className="bg-white rounded-xl shadow-md p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Recent Submissions</h3>
            
            {recentSubmissions.length > 0 ? (
              <div className="space-y-4">
                {recentSubmissions.map((submission) => (
                  <div 
                    key={submission.id} 
                    className="border-b border-gray-100 pb-4 last:border-0 cursor-pointer hover:bg-gray-50 p-2 rounded transition-colors"
                    onClick={() => navigate(`/results/${submission.id}`)}
                  >
                    <div className="flex justify-between items-start">
                      <div className="flex-1">
                        <p className="font-medium text-gray-900 truncate">
                          {submission.title || (submission.input_url ? 'URL Article' : 'Untitled')}
                        </p>
                        <p className="text-xs text-gray-500 mt-1">
                          {new Date(submission.created_at).toLocaleDateString()}
                          {submission.input_url && (
                            <span className="ml-2 text-blue-500">
                              <LinkIcon className="w-3 h-3 inline mr-1" />
                              URL
                            </span>
                          )}
                        </p>
                      </div>
                      <span className={`flex items-center px-2 py-1 text-xs font-medium rounded-full ${getStatusColor(submission.status)}`}>
                        {getStatusIcon(submission.status)}
                        <span className="ml-1">{submission.status}</span>
                      </span>
                    </div>
                    <div className="flex items-center text-xs text-gray-500 mt-2">
                      <span className="bg-gray-100 px-2 py-1 rounded mr-2">
                        {submission.claims_count || 0} claims
                      </span>
                      {submission.overall_confidence && (
                        <span className="bg-gray-100 px-2 py-1 rounded">
                          {Math.round(submission.overall_confidence * 100)}% confidence
                        </span>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-center py-6">
                <FileText className="w-12 h-12 text-gray-300 mx-auto mb-3" />
                <p className="text-gray-500">No recent submissions</p>
                <p className="text-sm text-gray-400 mt-1">Your submissions will appear here</p>
              </div>
            )}
            
            <button
              onClick={() => navigate('/history')}
              className="w-full mt-4 text-center text-blue-600 hover:text-blue-700 font-medium text-sm"
            >
              View All History →
            </button>
          </div>

          {/* Supported Sources */}
          <div className="bg-white rounded-xl shadow-md p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Supported Sources</h3>
            <div className="space-y-2 text-sm text-gray-600">
              <div className="flex items-center">
                <CheckCircle className="w-4 h-4 text-green-500 mr-2" />
                News websites (BBC, CNN, Reuters, etc.)
              </div>
              <div className="flex items-center">
                <CheckCircle className="w-4 h-4 text-green-500 mr-2" />
                Academic publications
              </div>
              <div className="flex items-center">
                <CheckCircle className="w-4 h-4 text-green-500 mr-2" />
                Government websites
              </div>
              <div className="flex items-center">
                <CheckCircle className="w-4 h-4 text-green-500 mr-2" />
                Health organizations
              </div>
              <div className="flex items-center">
                <CheckCircle className="w-4 h-4 text-green-500 mr-2" />
                Fact-checking websites
              </div>
              <div className="flex items-center mt-2 pt-2 border-t border-gray-100">
                <LinkIcon className="w-4 h-4 text-blue-500 mr-2" />
                <span className="text-blue-600 font-medium">URL Support:</span>
                <span className="ml-2">Most article-based websites</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}