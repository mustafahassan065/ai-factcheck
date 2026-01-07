import { useState, useEffect, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { 
  CheckCircle, XCircle, AlertCircle, Clock, Download, Share2, 
  ArrowLeft, BarChart3, ExternalLink, Info, TrendingUp, 
  Target, Shield, BookOpen, Search, Filter, Globe,
  FileText, Link as LinkIcon
} from 'lucide-react';
import { apiService } from '../services/api';
import toast from 'react-hot-toast';
import html2canvas from 'html2canvas';
import jsPDF from 'jspdf';

const getHostname = (url) => {
  try {
    if (!url || typeof url !== 'string' || !url.startsWith('http')) {
      return 'Official Source'; 
    }
    return new URL(url).hostname.replace('www.', '');
  } catch (e) {
    return 'Source';
  }
};

const getSourceInfo = (factcheck) => {
  if (!factcheck) return null;
  
  if (factcheck.input_url) {
    try {
      const url = new URL(factcheck.input_url);
      return {
        type: 'url',
        url: factcheck.input_url,
        domain: url.hostname.replace('www.', ''),
        display: `Article from ${url.hostname.replace('www.', '')}`
      };
    } catch (e) {
      return {
        type: 'url',
        url: factcheck.input_url,
        domain: 'unknown',
        display: 'URL Article'
      };
    }
  } else if (factcheck.input_text) {
    return {
      type: 'text',
      display: 'Text Input'
    };
  }
  return null;
};

// Helper function to safely extract evidence text
const getEvidenceText = (evidence) => {
  if (!evidence) return '';
  
  if (typeof evidence === 'string') {
    return evidence;
  }
  
  if (typeof evidence === 'object') {
    return evidence.text || evidence.title || evidence.snippet || 
           evidence.description || JSON.stringify(evidence);
  }
  
  return String(evidence);
};

// Helper function to safely extract evidence source
const getEvidenceSource = (evidence) => {
  if (!evidence || typeof evidence !== 'object') return '';
  
  return evidence.source || evidence.publisher || evidence.hostname || '';
};

export default function EnhancedResults() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [factcheck, setFactcheck] = useState(null);
  const [claims, setClaims] = useState([]);
  const [activeClaim, setActiveClaim] = useState(null);
  const [filter, setFilter] = useState('all');
  const [downloadingPDF, setDownloadingPDF] = useState(false);
  const sourceInfo = getSourceInfo(factcheck);
  const reportRef = useRef();

  useEffect(() => {
    if (id) {
      fetchResults();
    }
  }, [id]);

  const fetchResults = async () => {
    try {
      setLoading(true);
      console.log("🔍 Fetching results for ID:", id);
      
      const response = await apiService.getFactCheckResult(id);
      console.log("✅ Full API Response:", response);
      
      // FIX: Access the data correctly
      const apiData = response.data;
      console.log("📊 API Data Structure:", apiData);
      
      // The factcheck data is in apiData.data
      const factcheckData = apiData.data;
      
      if (!factcheckData) {
        console.error("❌ No factcheck data found in response");
        toast.error("No data found in response");
        return;
      }
      
      console.log("📈 FactCheck Data:", factcheckData);
      console.log("📊 Claims Found:", factcheckData.extracted_claims?.length || 0);
      
      // Clean and validate claims data
      const cleanedClaims = (factcheckData.extracted_claims || []).map(claim => {
        // Ensure evidence_samples is always an array of strings
        let evidenceSamples = claim.evidence_samples || [];
        if (evidenceSamples && !Array.isArray(evidenceSamples)) {
          evidenceSamples = [evidenceSamples];
        }
        
        // Convert evidence objects to strings
        evidenceSamples = evidenceSamples.map(evidence => {
          if (typeof evidence === 'string') {
            return evidence;
          }
          if (typeof evidence === 'object') {
            return getEvidenceText(evidence);
          }
          return String(evidence);
        });
        
        return {
          ...claim,
          evidence_samples: evidenceSamples,
          services_used: claim.services_used || [],
          evidence_count: evidenceSamples.length
        };
      });
      
      if (factcheckData.extracted_claims) {
        factcheckData.extracted_claims.forEach((claim, idx) => {
          console.log(`Claim ${idx + 1}:`, {
            text: claim.claim_text?.substring(0, 50),
            truth_level: claim.truth_level,
            truth_score: claim.truth_score,
            services_used: claim.services_used,
            evidence_samples_type: Array.isArray(claim.evidence_samples) ? 
              claim.evidence_samples.map(e => typeof e) : 'not array'
          });
        });
      }
      
      setFactcheck(factcheckData);
      setClaims(cleanedClaims);
      
      if (cleanedClaims.length > 0) {
        setActiveClaim(cleanedClaims[0]);
      } else {
        console.warn("⚠️ No claims found in factcheck data");
      }
      
    } catch (error) {
      console.error('❌ Error fetching results:', error);
      console.error('Error details:', {
        message: error.message,
        status: error.response?.status,
        data: error.response?.data
      });
      toast.error('Failed to load results: ' + (error.response?.data?.detail || error.message || 'Unknown error'));
      navigate('/history');
    } finally {
      setLoading(false);
    }
  };
  
  const getTruthLevelColor = (level) => {
    if (!level) return 'bg-gray-100 text-gray-800 border-gray-200';
    
    switch (level.toLowerCase()) {
      case 'true':
      case 'probablytrue':
      case 'probably_true':
        return 'bg-green-100 text-green-800 border-green-200';
      case 'mixed':
      case 'partlytrue':
      case 'partly_true':
        return 'bg-yellow-100 text-yellow-800 border-yellow-200';
      case 'false':
      case 'probablyfalse':
      case 'probably_false':
      case 'likelyfalse':
      case 'likely_false':
        return 'bg-red-100 text-red-800 border-red-200';
      default:
        return 'bg-gray-100 text-gray-800 border-gray-200';
    }
  };

  const getTruthLevelIcon = (level) => {
    if (!level) return <Clock className="w-4 h-4" />;
    
    switch (level.toLowerCase()) {
      case 'true':
      case 'probablytrue':
      case 'probably_true':
        return <CheckCircle className="w-4 h-4" />;
      case 'mixed':
      case 'partlytrue':
      case 'partly_true':
        return <AlertCircle className="w-4 h-4" />;
      case 'false':
      case 'probablyfalse':
      case 'probably_false':
      case 'likelyfalse':
      case 'likely_false':
        return <XCircle className="w-4 h-4" />;
      default:
        return <Clock className="w-4 h-4" />;
    }
  };

  const getTruthLevelText = (level) => {
    if (!level) return 'Unverified';
    
    switch (level.toLowerCase()) {
      case 'true': return 'True';
      case 'probablytrue':
      case 'probably_true': return 'Probably True';
      case 'mixed': 
      case 'partlytrue':
      case 'partly_true': return 'Mixed Evidence';
      case 'false': return 'False';
      case 'probablyfalse':
      case 'probably_false': return 'Probably False';
      case 'likelyfalse':
      case 'likely_false': return 'Likely False';
      default: return 'Unverified';
    }
  };

  const getConfidenceColor = (score) => {
    if (score === null || score === undefined) return 'text-gray-600';
    if (score >= 0.8) return 'text-green-600';
    if (score >= 0.6) return 'text-yellow-600';
    if (score >= 0.4) return 'text-orange-600';
    return 'text-red-600';
  };

  const getConfidenceLevel = (score) => {
    if (score === null || score === undefined) return 'Not Calculated';
    if (score >= 0.8) return 'High Confidence';
    if (score >= 0.6) return 'Moderate Confidence';
    if (score >= 0.4) return 'Low Confidence';
    return 'Very Low Confidence';
  };

  const filteredClaims = claims.filter(claim => {
    if (filter === 'all') return true;
    if (filter === 'true') return ['true', 'probablytrue', 'probably_true'].includes(claim.truth_level?.toLowerCase());
    if (filter === 'mixed') return ['mixed', 'partlytrue', 'partly_true'].includes(claim.truth_level?.toLowerCase());
    if (filter === 'false') return ['false', 'probablyfalse', 'probably_false', 'likelyfalse', 'likely_false'].includes(claim.truth_level?.toLowerCase());
    return claim.truth_level?.toLowerCase() === filter;
  });

  const calculateOverallAccuracy = () => {
    if (!claims.length) return 0;
    const trueClaims = claims.filter(c => 
      ['true', 'probablytrue', 'probably_true'].includes(c.truth_level?.toLowerCase())
    ).length;
    return Math.round((trueClaims / claims.length) * 100);
  };

  // New PDF Download Function
  const downloadPDFReport = async () => {
    if (!factcheck || downloadingPDF) return;
    
    setDownloadingPDF(true);
    toast.loading('Generating PDF report...', { id: 'pdf-gen' });
    
    try {
      // Create PDF
      const pdf = new jsPDF('portrait', 'pt', 'a4');
      
      // Add logo/header
      pdf.setFontSize(28);
      pdf.setTextColor(0, 100, 200);
      pdf.text('FactCheck Report', 40, 60);
      
      pdf.setFontSize(12);
      pdf.setTextColor(100, 100, 100);
      pdf.text(`Report ID: ${id}`, 40, 85);
      pdf.text(`Generated: ${new Date().toLocaleDateString()}`, 40, 100);
      
      // Add factcheck info
      pdf.setFontSize(16);
      pdf.setTextColor(0, 0, 0);
      pdf.text('Analysis Summary', 40, 130);
      
      pdf.setFontSize(11);
      pdf.setTextColor(50, 50, 50);
      
      let yPos = 160;
      
      // Title
      pdf.text(`Title: ${factcheck.title || 'Untitled Analysis'}`, 40, yPos);
      yPos += 20;
      
      // Source
      if (factcheck.input_url) {
        pdf.text(`Source URL: ${factcheck.input_url}`, 40, yPos);
      } else {
        pdf.text(`Source: Text Input`, 40, yPos);
      }
      yPos += 20;
      
      // Date
      pdf.text(`Analyzed: ${new Date(factcheck.created_at).toLocaleDateString()}`, 40, yPos);
      yPos += 20;
      
      // Processing time
      pdf.text(`Processing Time: ${Math.round(factcheck.processing_time || 0)} seconds`, 40, yPos);
      yPos += 30;
      
      // Statistics
      pdf.setFontSize(16);
      pdf.setTextColor(0, 0, 0);
      pdf.text('Verification Statistics', 40, yPos);
      yPos += 30;
      
      pdf.setFontSize(11);
      pdf.setTextColor(50, 50, 50);
      
      
      pdf.text(`• Total Claims Analyzed: ${claims.length}`, 40, yPos);
      yPos += 18;
      
      
      pdf.setTextColor(50, 50, 50);
      pdf.text(`• Overall Confidence: ${Math.round((factcheck.overall_confidence || 0) * 100)}%`, 40, yPos);
      yPos += 40;
      
      // Claims Analysis
      pdf.setFontSize(16);
      pdf.setTextColor(0, 0, 0);
      pdf.text('Detailed Claim Analysis', 40, yPos);
      yPos += 30;
      
      // Add each claim
      pdf.setFontSize(11);
      let claimNumber = 1;
      
      for (const claim of claims.slice(0, 10)) { // Limit to 10 claims in PDF
        if (yPos > 700) {
          pdf.addPage();
          yPos = 40;
        }
        
        pdf.setFontSize(12);
        pdf.setTextColor(0, 0, 0);
        pdf.text(`${claimNumber}. ${getTruthLevelText(claim.truth_level)}`, 40, yPos);
        yPos += 20;
        
        pdf.setFontSize(10);
        pdf.setTextColor(50, 50, 50);
        
        // Claim text (truncated if too long)
        const claimText = claim.claim_text || 'No text';
        const maxLength = 120;
        const displayText = claimText.length > maxLength ? claimText.substring(0, maxLength) + '...' : claimText;
        
        pdf.text(`   "${displayText}"`, 50, yPos);
        yPos += 20;
        
        // Claim details
        pdf.text(`   • Verification: ${Math.round((claim.truth_score || 0) * 100)}% confidence`, 50, yPos);
        yPos += 15;
        
        pdf.text(`   • Evidence Found: ${claim.evidence_count || 0} pieces`, 50, yPos);
        yPos += 15;
        
        pdf.text(`   • Sources Checked: ${claim.services_used?.length || 0} services`, 50, yPos);
        yPos += 25;
        
        claimNumber++;
      }
      
      // Footer
      const pageCount = pdf.getNumberOfPages();
      for (let i = 1; i <= pageCount; i++) {
        pdf.setPage(i);
        pdf.setFontSize(10);
        pdf.setTextColor(150, 150, 150);
        pdf.text(`Page ${i} of ${pageCount}`, pdf.internal.pageSize.width - 100, pdf.internal.pageSize.height - 20);
        pdf.text('Generated by FactCheck AI System', 40, pdf.internal.pageSize.height - 20);
      }
      
      // Save PDF
      pdf.save(`factcheck-report-${id}-${new Date().getTime()}.pdf`);
      
      toast.dismiss('pdf-gen');
      toast.success('PDF report downloaded!');
      
    } catch (error) {
      console.error('Error generating PDF:', error);
      toast.dismiss('pdf-gen');
      toast.error('Failed to generate PDF');
    } finally {
      setDownloadingPDF(false);
    }
  };

  // Keep original JSON download as fallback
  const downloadJSONReport = () => {
    if (!factcheck) {
      toast.error('No factcheck data available');
      return;
    }
    
    const report = {
      title: factcheck.title,
      status: factcheck.status,
      overall_confidence: factcheck.overall_confidence,
      processing_time: factcheck.processing_time,
      created_at: factcheck.created_at,
      claims: claims.map(c => ({
        claim_text: c.claim_text,
        truth_level: c.truth_level,
        truth_score: c.truth_score,
        confidence_score: c.confidence_score,
        services_used: c.services_used || [],
        evidence_count: c.evidence_count || 0
      }))
    };
    
    const blob = new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `factcheck-report-${id}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
    toast.success('JSON report downloaded!');
  };

  // Combined download function with option
  const handleDownload = () => {
    // You can show a menu here or just default to PDF
    downloadPDFReport();
  };

  const shareResults = () => {
    if (navigator.share) {
      navigator.share({
        title: factcheck.title || 'Fact Check Results',
        text: `Check out these fact check results: ${calculateOverallAccuracy()}% accuracy`,
        url: window.location.href,
      });
    } else {
      navigator.clipboard.writeText(window.location.href);
      toast.success('Link copied to clipboard!');
    }
  };

  const testBackendData = async () => {
    try {
      const response = await apiService.debugFactCheck(id);
      console.log("🔍 Debug Backend Data:", response.data);
      toast.success(`Backend has ${response.data.claims_count} claims`);
    } catch (error) {
      console.error("❌ Debug test failed:", error);
      toast.error("Debug test failed");
    }
  };

  if (loading) {
    return (
      <div className="max-w-7xl mx-auto">
        <div className="bg-white rounded-xl shadow-md p-12 text-center">
          <div className="animate-spin rounded-full h-16 w-16 border-b-2 border-blue-600 mx-auto mb-6"></div>
          <h3 className="text-2xl font-semibold text-gray-900 mb-3">Analyzing Results</h3>
          <p className="text-gray-600">Processing verification data from pipeline...</p>
        </div>
      </div>
    );
  }

  if (!factcheck) {
    return (
      <div className="max-w-7xl mx-auto">
        <div className="bg-white rounded-xl shadow-md p-12 text-center">
          <AlertCircle className="w-16 h-16 text-red-400 mx-auto mb-6" />
          <h3 className="text-2xl font-semibold text-gray-900 mb-3">Results Not Found</h3>
          <p className="text-gray-600 mb-6">The fact check results you're looking for don't exist or have been deleted.</p>
          <button
            onClick={() => navigate('/history')}
            className="px-6 py-3 bg-blue-600 text-white font-medium rounded-lg hover:bg-blue-700 transition-colors"
          >
            View History
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-7xl mx-auto px-4 py-8">
      {/* Header */}
      <div className="mb-8">
        <div className="flex items-center justify-between mb-6">
          <button onClick={() => navigate('/history')} className="flex items-center text-blue-600 hover:text-blue-700 font-medium">
            <ArrowLeft className="w-5 h-5 mr-2" />
            Back to History
          </button>
          <div className="flex space-x-3">
            {factcheck?.input_url && (
              <a
                href={factcheck.input_url}
                target="_blank"
                rel="noopener noreferrer"
                className="flex items-center px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 transition-colors"
              >
                <ExternalLink className="w-4 h-4 mr-2" />
                View Original
              </a>
            )}
            <button
              onClick={handleDownload}
              disabled={downloadingPDF}
              className="flex items-center px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors disabled:opacity-50"
            >
              {downloadingPDF ? (
                <>
                  <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2"></div>
                  Generating PDF...
                </>
              ) : (
                <>
                  <FileText className="w-4 h-4 mr-2" />
                  Download PDF Report
                </>
              )}
            </button>
            <button
              onClick={shareResults}
              className="flex items-center px-4 py-2 bg-purple-600 text-white rounded-lg hover:bg-purple-700 transition-colors"
            >
              <Share2 className="w-4 h-4 mr-2" />
              Share
            </button>
          </div>
        </div>
        
        {/* Source Information */}
        {sourceInfo && (
          <div className="mb-4">
            <div className="inline-flex items-center px-3 py-2 bg-gray-100 rounded-lg text-gray-700">
              {sourceInfo.type === 'url' ? (
                <>
                  <LinkIcon className="w-4 h-4 mr-2" />
                  <span className="mr-2">Source:</span>
                  <a 
                    href={sourceInfo.url} 
                    target="_blank" 
                    rel="noopener noreferrer"
                    className="text-blue-600 hover:underline font-medium"
                  >
                    {sourceInfo.domain}
                  </a>
                  <ExternalLink className="w-3 h-3 ml-1" />
                </>
              ) : (
                <>
                  <FileText className="w-4 h-4 mr-2" />
                  <span>Source: Text Input</span>
                </>
              )}
            </div>
            {factcheck?.source_type && (
              <span className="ml-3 inline-block px-2 py-1 bg-blue-100 text-blue-800 text-xs rounded">
                {factcheck.source_type.replace('_', ' ')}
              </span>
            )}
          </div>
        )}
        
        <div className="bg-gradient-to-r from-blue-50 to-indigo-50 rounded-2xl p-8 border border-blue-100">
          <div className="flex flex-col lg:flex-row lg:items-center justify-between">
            <div className="mb-6 lg:mb-0">
              <h1 className="text-3xl lg:text-4xl font-bold text-gray-900 mb-3">
                {factcheck?.title || (factcheck?.input_url ? 'URL Article Analysis' : 'Fact Check Analysis')}
              </h1>
              <div className="flex flex-wrap items-center gap-4">
                <div className={`inline-flex items-center px-4 py-2 rounded-full text-sm font-medium ${
                  factcheck?.overall_confidence >= 0.7 ? 'bg-green-100 text-green-800' :
                  factcheck?.overall_confidence >= 0.4 ? 'bg-yellow-100 text-yellow-800' :
                  'bg-red-100 text-red-800'
                }`}>
                  <Shield className="w-4 h-4 mr-2" />
                  {factcheck?.overall_confidence >= 0.7 ? 'Verified' :
                   factcheck?.overall_confidence >= 0.4 ? 'Probably true' :
                   'Low Confidence'}
                </div>
                <div className="text-gray-600 text-sm">
                  <Clock className="w-4 h-4 inline mr-1" />
                  Processed in {Math.round(factcheck?.processing_time || 0)}s
                </div>
                {factcheck?.input_url && (
                  <div className="text-gray-600 text-sm">
                    <LinkIcon className="w-4 h-4 inline mr-1" />
                    URL Analysis
                  </div>
                )}
              </div>
            </div>
            
          </div>
        </div>
      </div>

      {/* Summary Stats */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
        <div className="bg-white rounded-xl shadow-sm p-6 border border-gray-100">
          <div className="flex items-center">
            <div className="p-3 bg-green-50 rounded-lg mr-4">
              <CheckCircle className="w-6 h-6 text-green-600" />
            </div>
            <div>
              <div className="text-2xl font-bold text-gray-900">
                {claims.filter(c => ['true', 'probablytrue', 'probably_true'].includes(c.truth_level?.toLowerCase())).length}
              </div>
              <div className="text-sm text-gray-600">True Claims</div>
            </div>
          </div>
        </div>
        
        <div className="bg-white rounded-xl shadow-sm p-6 border border-gray-100">
          <div className="flex items-center">
            <div className="p-3 bg-yellow-50 rounded-lg mr-4">
              <AlertCircle className="w-6 h-6 text-yellow-600" />
            </div>
            <div>
              <div className="text-2xl font-bold text-gray-900">
                {claims.filter(c => ['mixed', 'partlytrue', 'partly_true'].includes(c.truth_level?.toLowerCase())).length}
              </div>
              <div className="text-sm text-gray-600">Probably True</div>
            </div>
          </div>
        </div>
        
        <div className="bg-white rounded-xl shadow-sm p-6 border border-gray-100">
          <div className="flex items-center">
            <div className="p-3 bg-red-50 rounded-lg mr-4">
              <XCircle className="w-6 h-6 text-red-600" />
            </div>
            <div>
              <div className="text-2xl font-bold text-gray-900">
                {claims.filter(c => ['false', 'probablyfalse', 'probably_false', 'likelyfalse', 'likely_false'].includes(c.truth_level?.toLowerCase())).length}
              </div>
              <div className="text-sm text-gray-600">False Claims</div>
            </div>
          </div>
        </div>
        
        <div className="bg-white rounded-xl shadow-sm p-6 border border-gray-100">
          <div className="flex items-center">
            <div className="p-3 bg-blue-50 rounded-lg mr-4">
              <BarChart3 className="w-6 h-6 text-blue-600" />
            </div>
            <div>
              <div className="text-2xl font-bold text-gray-900">
                {factcheck.overall_confidence ? Math.round(factcheck.overall_confidence * 100) : 0}%
              </div>
              <div className="text-sm text-gray-600">Confidence</div>
            </div>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Claims List */}
        <div className="lg:col-span-2">
          <div className="bg-white rounded-xl shadow-sm p-6 border border-gray-100 mb-6">
            <div className="flex items-center justify-between mb-6">
              <h3 className="text-lg font-semibold text-gray-900">
                Claims ({claims.length})
              </h3>
              <div className="relative">
                <Filter className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 w-4 h-4" />
                <select
                  value={filter}
                  onChange={(e) => setFilter(e.target.value)}
                  className="pl-10 pr-4 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                >
                  <option value="all">All Claims</option>
                  <option value="true">True Only</option>
                  <option value="mixed">Probably True</option>
                  <option value="false">False Only</option>
                  <option value="unverified">Unverified</option>
                </select>
              </div>
            </div>
            
            <div className="space-y-4">
              {filteredClaims.map((claim, index) => (
                <div
                  key={claim.id || index}
                  className={`p-4 border rounded-lg cursor-pointer transition-all hover:shadow-md ${
                    activeClaim?.id === claim.id
                      ? 'border-blue-300 bg-blue-50'
                      : 'border-gray-200 hover:border-blue-200'
                  }`}
                  onClick={() => setActiveClaim(claim)}
                >
                  <div className="flex items-start justify-between">
                    <div className="flex-1">
                      <div className="flex items-center gap-3 mb-2">
                        <span className={`inline-flex items-center px-3 py-1 rounded-full text-xs font-medium ${getTruthLevelColor(claim.truth_level)}`}>
                          {getTruthLevelIcon(claim.truth_level)}
                          <span className="ml-1.5">{getTruthLevelText(claim.truth_level)}</span>
                        </span>
                        {claim.truth_score !== null && claim.truth_score !== undefined && (
                          <span className={`text-sm font-medium ${getConfidenceColor(claim.truth_score)}`}>
                            {Math.round((claim.truth_score || 0) * 100)}% confidence
                          </span>
                        )}
                      </div>
                      <p className="text-gray-800 line-clamp-2">{claim.claim_text || 'No claim text'}</p>
                      <div className="flex items-center text-xs text-gray-500 mt-2">
                        {claim.claim_type && (
                          <span className="bg-gray-100 px-2 py-1 rounded mr-2">
                            {claim.claim_type}
                          </span>
                        )}
                        {claim.services_used && claim.services_used.length > 0 && (
                          <span className="bg-gray-100 px-2 py-1 rounded mr-2">
                            {claim.services_used.length} services
                          </span>
                        )}
                        {claim.evidence_count > 0 && (
                          <span className="bg-gray-100 px-2 py-1 rounded">
                            {claim.evidence_count} evidence
                          </span>
                        )}
                      </div>
                    </div>
                    <div className="text-right">
                      <div className="text-2xl font-bold text-gray-900">
                        {claim.confidence_score ? Math.round(claim.confidence_score * 100) : 0}%
                      </div>
                      <div className="text-xs text-gray-500">Extraction Score</div>
                    </div>
                  </div>
                </div>
              ))}
              
              {filteredClaims.length === 0 && (
                <div className="text-center py-12">
                  <Search className="w-12 h-12 text-gray-300 mx-auto mb-4" />
                  <p className="text-gray-500">No claims found for the selected filter</p>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Claim Details */}
        <div className="lg:col-span-1">
          <div className="bg-white rounded-xl shadow-sm p-6 border border-gray-100 sticky top-8">
            <h3 className="text-lg font-semibold text-gray-900 mb-6">
              Claim Details
            </h3>
            
            {activeClaim ? (
              <div>
                <div className="mb-6">
                  <h4 className="text-sm font-medium text-gray-700 mb-2">Verification Result</h4>
                  <div className="flex items-center justify-between p-4 bg-gray-50 rounded-lg">
                    <div className="flex items-center">
                      <div className={`p-2 rounded-lg mr-3 ${getTruthLevelColor(activeClaim.truth_level)}`}>
                        {getTruthLevelIcon(activeClaim.truth_level)}
                      </div>
                      <div>
                        <div className="font-medium text-gray-900">{getTruthLevelText(activeClaim.truth_level)}</div>
                        <div className="text-sm text-gray-500">{getConfidenceLevel(activeClaim.truth_score)}</div>
                      </div>
                    </div>
                    <div className="text-right">
                      <div className="text-3xl font-bold text-gray-900">
                        {activeClaim.truth_score ? Math.round(activeClaim.truth_score * 100) : 0}%
                      </div>
                      <div className="text-xs text-gray-500">Score</div>
                    </div>
                  </div>
                </div>

                <div className="mb-6">
                  <h4 className="text-sm font-medium text-gray-700 mb-2">Claim Text</h4>
                  <p className="text-gray-800 bg-gray-50 p-4 rounded-lg">
                    {activeClaim.claim_text || 'No claim text available'}
                  </p>
                </div>

                {activeClaim.claim_type && (
                  <div className="mb-6">
                    <h4 className="text-sm font-medium text-gray-700 mb-2">Claim Type</h4>
                    <span className="inline-block px-3 py-1 bg-blue-100 text-blue-800 rounded-full text-sm">
                      {activeClaim.claim_type}
                    </span>
                  </div>
                )}

                {activeClaim.services_used && activeClaim.services_used.length > 0 && (
                  <div className="mb-6">
                    <h4 className="text-sm font-medium text-gray-700 mb-2">Sources Checked</h4>
                    <div className="flex flex-wrap gap-2">
                      {activeClaim.services_used.map((service, idx) => (
                        <span key={idx} className="px-3 py-1 bg-gray-100 text-gray-800 rounded-full text-xs">
                          {service}
                        </span>
                      ))}
                    </div>
                  </div>
                )}

                {activeClaim.evidence_samples && activeClaim.evidence_samples.length > 0 && (
                  <div className="mb-6">
                    <h4 className="text-sm font-medium text-gray-700 mb-2">Supporting Evidence</h4>
                    <div className="space-y-2">
                      {activeClaim.evidence_samples.slice(0, 3).map((evidence, idx) => {
                        const evidenceText = getEvidenceText(evidence);
                        const evidenceSource = getEvidenceSource(evidence);
                        
                        return (
                          <div key={idx} className="p-3 bg-green-50 border border-green-100 rounded text-sm">
                            <div className="flex items-center text-green-700 mb-1">
                              <CheckCircle className="w-4 h-4 mr-2" />
                              <span className="font-medium">Evidence {idx + 1}</span>
                              {evidenceSource && (
                                <span className="text-xs text-green-600 ml-2">({evidenceSource})</span>
                              )}
                            </div>
                            <p className="text-green-800 line-clamp-3">{evidenceText}</p>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                )}

                {activeClaim.suspicion_score !== null && activeClaim.suspicion_score !== undefined && activeClaim.suspicion_score > 0.3 && (
                  <div className="mb-6">
                    <h4 className="text-sm font-medium text-gray-700 mb-2">Suspicion Score</h4>
                    <div className="flex items-center">
                      <div className="w-full bg-gray-200 rounded-full h-2.5 mr-3">
                        <div 
                          className={`h-2.5 rounded-full ${activeClaim.suspicion_score > 0.6 ? 'bg-red-600' : 'bg-yellow-500'}`}
                          style={{ width: `${Math.min(activeClaim.suspicion_score * 100, 100)}%` }}
                        ></div>
                      </div>
                      <span className="text-sm font-medium">
                        {Math.round(activeClaim.suspicion_score * 100)}%
                      </span>
                    </div>
                    <p className="text-xs text-gray-500 mt-1">
                      {activeClaim.suspicion_score > 0.6 ? 'High suspicion of misinformation' : 
                       activeClaim.suspicion_score > 0.3 ? 'Moderate suspicion' : 'Low suspicion'}
                    </p>
                  </div>
                )}
              </div>
            ) : (
              <div className="text-center py-12">
                <Info className="w-12 h-12 text-gray-300 mx-auto mb-4" />
                <p className="text-gray-500">Select a claim to view details</p>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Hidden div for PDF generation */}
      <div ref={reportRef} className="hidden">
        {/* This div can be used for more complex PDF generation if needed */}
      </div>
    </div>
  );
}