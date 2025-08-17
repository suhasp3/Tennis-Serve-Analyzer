import React, { useState, useRef } from 'react';
import './App.css';

const API_BASE_URL = process.env.REACT_APP_BACKEND_URL || 'http://localhost:8001';

function App() {
  const [selectedFile, setSelectedFile] = useState(null);
  const [analysisResult, setAnalysisResult] = useState(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [djokovic, setDjokovic] = useState(null);
  const fileInputRef = useRef(null);

  // Load Djokovic baseline on component mount
  React.useEffect(() => {
    const loadBaseline = async () => {
      try {
        const response = await fetch(`${API_BASE_URL}/api/djokovic-baseline`);
        if (response.ok) {
          const data = await response.json();
          setDjokovic(data.baseline);
        }
      } catch (error) {
        console.error('Failed to load baseline:', error);
      }
    };
    
    loadBaseline();
  }, []);

  const handleFileSelect = (event) => {
    const file = event.target.files[0];
    if (file) {
      setSelectedFile(file);
      setAnalysisResult(null);
    }
  };

  const handleAnalyze = async () => {
    if (!selectedFile) return;
    
    setIsAnalyzing(true);
    
    try {
      const formData = new FormData();
      formData.append('file', selectedFile);
      
      const response = await fetch(`${API_BASE_URL}/api/analyze-serve`, {
        method: 'POST',
        body: formData,
      });
      
      if (!response.ok) {
        throw new Error('Analysis failed');
      }
      
      const result = await response.json();
      setAnalysisResult(result);
    } catch (error) {
      alert('Analysis failed: ' + error.message);
    } finally {
      setIsAnalyzing(false);
    }
  };

  const resetAnalysis = () => {
    setSelectedFile(null);
    setAnalysisResult(null);
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  const getScoreColor = (score) => {
    if (score >= 90) return 'text-green-600';
    if (score >= 80) return 'text-blue-600';
    if (score >= 70) return 'text-yellow-600';
    if (score >= 60) return 'text-orange-600';
    return 'text-red-600';
  };

  const getGradeColor = (grade) => {
    const colors = {
      'A': 'bg-green-100 text-green-800',
      'B': 'bg-blue-100 text-blue-800',
      'C': 'bg-yellow-100 text-yellow-800',
      'D': 'bg-orange-100 text-orange-800',
      'F': 'bg-red-100 text-red-800'
    };
    return colors[grade] || 'bg-gray-100 text-gray-800';
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
      <div className="container mx-auto px-4 py-8">
        {/* Header */}
        <div className="text-center mb-12">
          <h1 className="text-5xl font-bold text-gray-900 mb-4">
            🎾 Tennis Serve Analyzer
          </h1>
          <p className="text-xl text-gray-600 max-w-3xl mx-auto">
            Upload your serve video and get professional analysis compared to Novak Djokovic's technique
          </p>
        </div>

        {!analysisResult ? (
          /* Upload Section */
          <div className="max-w-2xl mx-auto">
            <div className="bg-white rounded-2xl shadow-xl p-8">
              <div className="text-center">
                <div className="border-3 border-dashed border-blue-300 rounded-xl p-12 hover:border-blue-400 transition-colors">
                  <div className="mx-auto w-16 h-16 bg-blue-100 rounded-full flex items-center justify-center mb-4">
                    <svg className="w-8 h-8 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
                    </svg>
                  </div>
                  
                  <h3 className="text-xl font-semibold text-gray-900 mb-2">
                    Upload Your Serve Video
                  </h3>
                  
                  <p className="text-gray-500 mb-6">
                    Supported formats: MP4, AVI, MOV, MKV
                  </p>
                  
                  <input
                    ref={fileInputRef}
                    type="file"
                    accept="video/*"
                    onChange={handleFileSelect}
                    className="hidden"
                    id="video-upload"
                  />
                  
                  <label
                    htmlFor="video-upload"
                    className="inline-flex items-center px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 cursor-pointer transition-colors font-medium"
                  >
                    Choose Video File
                  </label>
                </div>
                
                {selectedFile && (
                  <div className="mt-6 p-4 bg-green-50 rounded-lg">
                    <div className="flex items-center justify-center space-x-2">
                      <svg className="w-5 h-5 text-green-600" fill="currentColor" viewBox="0 0 20 20">
                        <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
                      </svg>
                      <span className="text-green-800 font-medium">{selectedFile.name}</span>
                    </div>
                    
                    <div className="mt-4 flex space-x-3 justify-center">
                      <button
                        onClick={handleAnalyze}
                        disabled={isAnalyzing}
                        className="px-8 py-3 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:opacity-50 disabled:cursor-not-allowed font-medium transition-colors"
                      >
                        {isAnalyzing ? (
                          <span className="flex items-center space-x-2">
                            <svg className="animate-spin w-5 h-5" fill="none" viewBox="0 0 24 24">
                              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                            </svg>
                            <span>Analyzing Serve...</span>
                          </span>
                        ) : (
                          'Analyze Serve'
                        )}
                      </button>
                      
                      <button
                        onClick={resetAnalysis}
                        className="px-6 py-3 bg-gray-200 text-gray-700 rounded-lg hover:bg-gray-300 font-medium transition-colors"
                      >
                        Reset
                      </button>
                    </div>
                  </div>
                )}
              </div>
            </div>
          </div>
        ) : (
          /* Results Section */
          <div className="max-w-7xl mx-auto">
            {/* Overall Score Card */}
            <div className="bg-white rounded-2xl shadow-xl p-8 mb-8">
              <div className="text-center">
                <div className="flex items-center justify-center space-x-6 mb-6">
                  <div className="text-center">
                    <div className={`text-6xl font-bold ${getScoreColor(analysisResult.comparison.overall_score)}`}>
                      {Math.round(analysisResult.comparison.overall_score)}
                    </div>
                    <div className="text-gray-500 font-medium">Overall Score</div>
                  </div>
                  
                  <div className="text-center">
                    <div className={`text-4xl font-bold px-4 py-2 rounded-lg ${getGradeColor(analysisResult.comparison.grade)}`}>
                      {analysisResult.comparison.grade}
                    </div>
                    <div className="text-gray-500 font-medium mt-1">Grade</div>
                  </div>
                </div>
                
                <div className="w-full bg-gray-200 rounded-full h-4">
                  <div 
                    className={`h-4 rounded-full transition-all duration-1000 ${
                      analysisResult.comparison.overall_score >= 90 ? 'bg-green-500' :
                      analysisResult.comparison.overall_score >= 80 ? 'bg-blue-500' :
                      analysisResult.comparison.overall_score >= 70 ? 'bg-yellow-500' :
                      analysisResult.comparison.overall_score >= 60 ? 'bg-orange-500' : 'bg-red-500'
                    }`}
                    style={{ width: `${Math.min(analysisResult.comparison.overall_score, 100)}%` }}
                  ></div>
                </div>
              </div>
            </div>

            <div className="grid md:grid-cols-2 gap-8 mb-8">
              {/* Detailed Metrics */}
              <div className="bg-white rounded-2xl shadow-xl p-6">
                <h2 className="text-2xl font-bold text-gray-900 mb-6">📊 Detailed Analysis</h2>
                
                {/* Knee Analysis */}
                <div className="mb-6 p-4 bg-blue-50 rounded-lg">
                  <div className="flex justify-between items-center mb-2">
                    <h3 className="text-lg font-semibold text-blue-900">🦵 Knee Drive</h3>
                    <span className={`text-lg font-bold ${getScoreColor(analysisResult.comparison.knee_analysis?.score || 0)}`}>
                      {Math.round(analysisResult.comparison.knee_analysis?.score || 0)}
                    </span>
                  </div>
                  <div className="text-sm text-blue-700 space-y-1">
                    <div>Your min angle: {analysisResult.comparison.knee_analysis?.user_min_angle?.toFixed(1)}°</div>
                    <div>Djokovic's min angle: {analysisResult.comparison.knee_analysis?.pro_min_angle?.toFixed(1)}°</div>
                    <div>Difference: {analysisResult.comparison.knee_analysis?.difference?.toFixed(1)}°</div>
                  </div>
                </div>

                {/* Elbow Analysis */}
                <div className="mb-6 p-4 bg-green-50 rounded-lg">
                  <div className="flex justify-between items-center mb-2">
                    <h3 className="text-lg font-semibold text-green-900">💪 Elbow Extension</h3>
                    <span className={`text-lg font-bold ${getScoreColor(analysisResult.comparison.elbow_analysis?.score || 0)}`}>
                      {Math.round(analysisResult.comparison.elbow_analysis?.score || 0)}
                    </span>
                  </div>
                  <div className="text-sm text-green-700 space-y-1">
                    <div>Your max angle: {analysisResult.comparison.elbow_analysis?.user_max_angle?.toFixed(1)}°</div>
                    <div>Djokovic's max angle: {analysisResult.comparison.elbow_analysis?.pro_max_angle?.toFixed(1)}°</div>
                    <div>Difference: {analysisResult.comparison.elbow_analysis?.difference?.toFixed(1)}°</div>
                  </div>
                </div>

                {/* Hip-Shoulder Separation */}
                <div className="mb-6 p-4 bg-purple-50 rounded-lg">
                  <div className="flex justify-between items-center mb-2">
                    <h3 className="text-lg font-semibold text-purple-900">🔄 Hip-Shoulder Rotation</h3>
                    <span className={`text-lg font-bold ${getScoreColor(analysisResult.comparison.hip_shoulder_analysis?.score || 0)}`}>
                      {Math.round(analysisResult.comparison.hip_shoulder_analysis?.score || 0)}
                    </span>
                  </div>
                  <div className="text-sm text-purple-700 space-y-1">
                    <div>Your max separation: {analysisResult.comparison.hip_shoulder_analysis?.user_max_separation?.toFixed(1)}°</div>
                    <div>Djokovic's max separation: {analysisResult.comparison.hip_shoulder_analysis?.pro_max_separation?.toFixed(1)}°</div>
                    <div>Difference: {analysisResult.comparison.hip_shoulder_analysis?.difference?.toFixed(1)}°</div>
                  </div>
                </div>

                {/* Timing Analysis */}
                <div className="p-4 bg-orange-50 rounded-lg">
                  <div className="flex justify-between items-center mb-2">
                    <h3 className="text-lg font-semibold text-orange-900">⏱️ Serve Timing</h3>
                    <span className={`text-lg font-bold ${getScoreColor(analysisResult.comparison.timing_analysis?.score || 0)}`}>
                      {Math.round(analysisResult.comparison.timing_analysis?.score || 0)}
                    </span>
                  </div>
                  <div className="text-sm text-orange-700 space-y-1">
                    <div>Your drive time: {analysisResult.comparison.timing_analysis?.user_drive_time_ms?.toFixed(0)}ms</div>
                    <div>Djokovic's drive time: {analysisResult.comparison.timing_analysis?.pro_drive_time_ms?.toFixed(0)}ms</div>
                    <div>Difference: {analysisResult.comparison.timing_analysis?.difference_ms?.toFixed(0)}ms</div>
                  </div>
                </div>
              </div>

              {/* Recommendations */}
              <div className="bg-white rounded-2xl shadow-xl p-6">
                <h2 className="text-2xl font-bold text-gray-900 mb-6">💡 Improvement Recommendations</h2>
                
                <div className="space-y-4">
                  {analysisResult.recommendations.map((rec, index) => (
                    <div key={index} className="p-4 bg-gradient-to-r from-blue-50 to-indigo-50 rounded-lg border-l-4 border-blue-500">
                      <div className="text-gray-800" dangerouslySetInnerHTML={{ __html: rec.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>') }} />
                    </div>
                  ))}
                </div>

                <div className="mt-8 p-4 bg-gray-50 rounded-lg">
                  <h3 className="font-semibold text-gray-900 mb-2">📈 Next Steps</h3>
                  <ul className="text-sm text-gray-700 space-y-1">
                    <li>• Practice the recommended techniques slowly first</li>
                    <li>• Record multiple serves to track consistency</li>
                    <li>• Work with a coach for personalized guidance</li>
                    <li>• Re-analyze your serve after making adjustments</li>
                  </ul>
                </div>
              </div>
            </div>

            {/* Action Buttons */}
            <div className="text-center">
              <button
                onClick={resetAnalysis}
                className="px-8 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 font-medium transition-colors mr-4"
              >
                Analyze Another Serve
              </button>
              
              <button
                onClick={() => window.print()}
                className="px-8 py-3 bg-gray-200 text-gray-700 rounded-lg hover:bg-gray-300 font-medium transition-colors"
              >
                Print Results
              </button>
            </div>
          </div>
        )}

        {/* Footer */}
        <div className="text-center mt-16 text-gray-500">
          <p>Professional serve analysis powered by MediaPipe and AI</p>
          <p className="mt-2">Compare your technique with tennis champions</p>
        </div>
      </div>
    </div>
  );
}

export default App;