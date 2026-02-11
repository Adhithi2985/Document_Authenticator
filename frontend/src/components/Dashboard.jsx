import { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import axios from 'axios';
import { motion, AnimatePresence } from 'framer-motion';
import { CheckCircle, AlertTriangle, FileText, Search, Activity, Type } from 'lucide-react';

export default function Dashboard() {
    const [file, setFile] = useState(null);
    const [loading, setLoading] = useState(false);
    const [result, setResult] = useState(null);
    const [activeTab, setActiveTab] = useState('visual'); // visual, text, forensic
    const [imgDimensions, setImgDimensions] = useState({ width: 0, height: 0, naturalWidth: 0, naturalHeight: 0 });

    const onDrop = useCallback(acceptedFiles => {
        setFile(acceptedFiles[0]);
        handleUpload(acceptedFiles[0]);
    }, []);

    const { getRootProps, getInputProps, isDragActive } = useDropzone({ onDrop });

    const handleUpload = async (uploadedFile) => {
        setLoading(true);
        setResult(null);

        const formData = new FormData();
        formData.append('file', uploadedFile);

        try {
            // Assuming backend is on localhost:8000
            const response = await axios.post('http://127.0.0.1:8000/api/analyze', formData, {
                headers: { 'Content-Type': 'multipart/form-data' }
            });
            setResult(response.data);
        } catch (error) {
            console.error("Upload failed", error);
            const errorMsg = error.response?.data?.detail || error.message;
            alert(`Analysis failed: ${errorMsg}`);
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="p-6 max-w-7xl mx-auto min-h-screen">
            {!result && !loading && (
                <div className="h-[70vh] flex flex-col items-center justify-center">
                    <div
                        {...getRootProps()}
                        className={`w-full max-w-2xl h-80 border-2 border-dashed rounded-3xl flex flex-col items-center justify-center cursor-pointer transition-all
              ${isDragActive ? 'border-primary bg-primary/10 scale-105' : 'border-gray-600 hover:border-primary/50 hover:bg-white/5'}`}
                    >
                        <input {...getInputProps()} />
                        <div className="w-16 h-16 bg-gradient-to-br from-primary to-purple-500 rounded-full flex items-center justify-center mb-4 shadow-lg shadow-primary/20">
                            <FileText className="text-white" size={28} />
                        </div>
                        <p className="text-xl font-medium mb-2">Drop your document here</p>
                        <p className="text-gray-400">or click to browse (JPG, PNG)</p>
                    </div>
                </div>
            )}

            {loading && (
                <div className="h-[70vh] flex flex-col items-center justify-center">
                    <div className="relative w-24 h-24 mb-6">
                        <div className="absolute inset-0 border-4 border-primary/20 rounded-full"></div>
                        <div className="absolute inset-0 border-4 border-primary rounded-full border-t-transparent animate-spin"></div>
                    </div>
                    <h2 className="text-2xl font-bold animate-pulse">Analyzing Document...</h2>
                    <p className="text-gray-400 mt-2">Running ELA, OCR, and ML verification</p>
                </div>
            )}

            {result && (
                <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 animate-in fade-in slide-in-from-bottom-8 duration-700">
                    {/* Main Visualization Area (2/3 width) */}
                    <div className="lg:col-span-2 space-y-6">
                        {/* Status Hero Card */}
                        <div className={`p-8 rounded-3xl flex flex-col items-center justify-center text-center transition-all shadow-2xl relative overflow-hidden
                            ${result.status === 'REAL' ? 'bg-gradient-to-br from-green-500/20 to-emerald-600/20 border border-green-500/30' :
                                result.status === 'FAKE' ? 'bg-gradient-to-br from-red-500/20 to-rose-600/20 border border-red-500/30' :
                                    'bg-gradient-to-br from-orange-500/20 to-amber-600/20 border border-orange-500/30'}`}>

                            <div className="absolute top-0 right-0 p-4 opacity-10">
                                {result.status === 'REAL' ? <CheckCircle size={160} /> : result.status === 'FAKE' ? <AlertTriangle size={160} /> : <Activity size={160} />}
                            </div>

                            <motion.div
                                initial={{ scale: 0.5, opacity: 0 }}
                                animate={{ scale: 1, opacity: 1 }}
                                className={`w-20 h-20 rounded-full flex items-center justify-center mb-4 shadow-xl
                                    ${result.status === 'REAL' ? 'bg-green-500' : result.status === 'FAKE' ? 'bg-red-500' : 'bg-orange-500'}`}>
                                {result.status === 'REAL' ? <CheckCircle size={40} className="text-white" /> : result.status === 'FAKE' ? <AlertTriangle size={40} className="text-white" /> : <Activity size={40} className="text-white" />}
                            </motion.div>

                            <h1 className="text-5xl font-black tracking-tight mb-2">
                                {result.status}
                            </h1>

                            <div className="flex items-center gap-4 mt-2">
                                <div className="text-center">
                                    <span className="text-xs uppercase font-bold text-gray-400 block mb-1 tracking-widest">Trust Score</span>
                                    <span className={`text-4xl font-black ${result.confidence_score > 80 ? 'text-green-400' : result.confidence_score < 40 ? 'text-red-400' : 'text-orange-400'}`}>
                                        {Math.floor(result.confidence_score)}%
                                    </span>
                                </div>
                                <div className="w-px h-10 bg-white/10" />
                                <div className="text-center">
                                    <span className="text-xs uppercase font-bold text-gray-400 block mb-1 tracking-widest">Type</span>
                                    <span className="text-2xl font-bold text-white uppercase">{result.document_type}</span>
                                </div>
                            </div>
                        </div>

                        {/* Image Viewer Card */}
                        <div className="glass-panel rounded-2xl p-6 relative min-h-[500px] flex items-center justify-center bg-black/40">
                            {activeTab === 'visual' && (
                                <div className="relative inline-block max-w-full">
                                    <img
                                        src={`http://127.0.0.1:8000/api/documents/${result.document_id}/image`}
                                        alt="Original"
                                        className="max-h-[600px] rounded object-contain"
                                        onLoad={(e) => {
                                            const img = e.target;
                                            setImgDimensions({
                                                width: img.clientWidth,
                                                height: img.clientHeight,
                                                naturalWidth: img.naturalWidth,
                                                naturalHeight: img.naturalHeight
                                            });
                                        }}
                                    />
                                    {/* Bounding boxes removed for cleaner display */}
                                </div>
                            )}

                            {activeTab === 'forensic' && result.ela_path && (
                                <div className="flex flex-col items-center">
                                    <img
                                        src={`http://127.0.0.1:8000/${result.ela_path}`}
                                        alt="ELA Analysis"
                                        className="max-h-[600px] rounded object-contain"
                                    />
                                    <p className="mt-4 text-sm text-gray-400 p-4 glass-panel rounded-xl max-w-lg">
                                        <strong className="text-primary block mb-1">How to read:</strong>
                                        Uniform noise suggests authenticity. High-contrast patches or distinct edges in specific areas often indicate where content was pasted or altered.
                                    </p>
                                </div>
                            )}

                            {activeTab === 'text' && (
                                <div className="w-full h-[500px] overflow-auto p-4 bg-slate-900 rounded font-mono text-sm whitespace-pre-wrap">
                                    {result.ocr_text || "No text extracted."}
                                </div>
                            )}
                        </div>

                        {/* View Controls */}
                        <div className="flex justify-center gap-4">
                            {[
                                { id: 'visual', label: 'Visual Inspection', icon: Search },
                                { id: 'forensic', label: 'Forensic ELA', icon: Activity },
                                { id: 'text', label: 'Extracted Text', icon: Type },
                            ].map(tab => (
                                <button
                                    key={tab.id}
                                    onClick={() => setActiveTab(tab.id)}
                                    className={`flex items-center gap-2 px-6 py-3 rounded-xl font-medium transition-all
                                        ${activeTab === tab.id
                                            ? 'bg-primary text-white shadow-lg shadow-primary/25 scale-105'
                                            : 'bg-white/5 text-gray-400 hover:bg-white/10'}`}
                                >
                                    <tab.icon size={18} />
                                    {tab.label}
                                </button>
                            ))}
                        </div>
                    </div>

                    {/* Analysis Sidebar (1/3 width) */}
                    <div className="space-y-6">
                        <div className="glass-panel p-6 rounded-2xl h-fit">
                            <h3 className="text-xl font-bold mb-6 flex items-center gap-2">
                                <Activity size={20} className="text-primary" />
                                Deep Analysis Results
                            </h3>

                            <div className="space-y-8">
                                {/* Verified Structural Elements */}
                                <div>
                                    <h4 className="text-[10px] font-bold text-gray-500 uppercase tracking-widest mb-3">Verified Structural Elements</h4>
                                    <div className="flex flex-wrap gap-2">
                                        {['signature', 'photo', 'qr_code'].map(elem => {
                                            const isDetected = result.detections?.some(d => d.name === elem);
                                            return (
                                                <div key={elem} className={`flex items-center gap-1.5 px-3 py-1.5 rounded-full border text-[10px] font-black uppercase tracking-tighter transition-all
                                                    ${isDetected ? 'bg-green-500/10 border-green-500/20 text-green-400' : 'bg-red-500/10 border-red-500/20 text-red-400 opacity-50'}`}>
                                                    {isDetected ? <CheckCircle size={10} /> : <AlertTriangle size={10} />}
                                                    {elem.replace('_', ' ')}
                                                </div>
                                            );
                                        })}
                                    </div>
                                </div>

                                {/* Enhanced Analysis Logs (Primary Output) */}
                                <div>
                                    <h4 className="text-[10px] font-bold text-gray-500 uppercase tracking-widest mb-4">Verification Evidence Logs</h4>
                                    {result.semantic_report?.flags?.length > 0 ? (
                                        <div className="space-y-3">
                                            {result.semantic_report.flags.map((flag, i) => {
                                                const isSuccess = flag.includes('✓');
                                                const isFailure = flag.includes('✗');
                                                const isWarning = flag.includes('⚠');

                                                return (
                                                    <div key={i} className={`flex gap-3 p-3 rounded-xl border transition-all
                                                        ${isSuccess ? 'bg-green-500/5 border-green-500/10 text-green-400' :
                                                            isFailure ? 'bg-red-500/5 border-red-500/10 text-red-400' :
                                                                isWarning ? 'bg-orange-500/5 border-orange-500/10 text-orange-400' :
                                                                    'bg-primary/5 border-primary/10 text-gray-300'}`}>
                                                        <div className={`w-1.5 h-1.5 rounded-full mt-1.5 shrink-0 
                                                            ${isSuccess ? 'bg-green-500' : isFailure ? 'bg-red-500' : isWarning ? 'bg-orange-500' : 'bg-primary'}`} />
                                                        <span className="text-xs font-medium leading-relaxed">{flag}</span>
                                                    </div>
                                                );
                                            })}
                                        </div>
                                    ) : (
                                        <div className="text-sm text-gray-500 italic">No logs available.</div>
                                    )}
                                </div>

                                {/* Hidden Details / Technical Evidence */}
                                <details className="group">
                                    <summary className="text-xs font-bold text-primary cursor-pointer hover:underline list-none flex items-center gap-2">
                                        <div className="w-1.5 h-1.5 bg-primary rounded-full group-open:rotate-180 transition-transform" />
                                        {result.mistakes?.length || 0} Technical Discrepancies Detected
                                    </summary>
                                    <div className="mt-4 space-y-4 animate-in slide-in-from-top-2">
                                        {result.mistakes?.map((mistake, i) => (
                                            <div key={i} className={`p-4 rounded-xl border ${mistake.severity === 'critical' ? 'bg-red-500/10 border-red-500/20' : 'bg-orange-500/10 border-orange-500/20'}`}>
                                                <div className="flex justify-between items-start mb-2">
                                                    <span className="text-[9px] font-black uppercase text-gray-400">{mistake.field}</span>
                                                </div>
                                                <div className="space-y-1">
                                                    <div className="text-xs">
                                                        <span className="text-gray-500">Found:</span> <span className="text-red-400 font-bold">{mistake.found}</span>
                                                    </div>
                                                    <div className="text-xs">
                                                        <span className="text-gray-500">Goal:</span> <span className="text-green-400 font-bold">{mistake.expected}</span>
                                                    </div>
                                                </div>
                                                <p className="mt-2 text-[10px] text-gray-400 leading-normal">{mistake.reason}</p>
                                            </div>
                                        ))}
                                    </div>
                                </details>

                                <button
                                    onClick={() => { setFile(null); setResult(null); }}
                                    className="w-full py-4 bg-white/5 hover:bg-white/10 border border-white/10 rounded-2xl text-sm font-bold transition-all mt-6"
                                >
                                    New Analysis
                                </button>
                            </div>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}
