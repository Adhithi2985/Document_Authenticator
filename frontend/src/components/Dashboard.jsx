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
            alert("Analysis failed. Ensure backend is running.");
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
                                            // Store scaling factors in a data attribute or state
                                            // Ideally we use state, but for a quick render update we can force a re-render or just use inline logic if valid
                                            // Let's use a robust approach with state
                                            setImgDimensions({
                                                width: img.clientWidth,
                                                height: img.clientHeight,
                                                naturalWidth: img.naturalWidth,
                                                naturalHeight: img.naturalHeight
                                            });
                                        }}
                                    />
                                    {/* Bounding Boxes for Visual Detections */}
                                    {imgDimensions.width > 0 && result.detections?.map((box, i) => {
                                        if (!box.bbox || box.bbox.length < 4) return null;
                                        const scaleX = imgDimensions.width / imgDimensions.naturalWidth;
                                        const scaleY = imgDimensions.height / imgDimensions.naturalHeight;
                                        return (
                                            <div
                                                key={`det-${i}`}
                                                className="absolute border-2 border-primary bg-primary/10"
                                                style={{
                                                    left: box.bbox[0] * scaleX,
                                                    top: box.bbox[1] * scaleY,
                                                    width: (box.bbox[2] - box.bbox[0]) * scaleX,
                                                    height: (box.bbox[3] - box.bbox[1]) * scaleY
                                                }}
                                            >
                                                <span className="absolute -top-6 left-0 bg-primary text-white text-[10px] px-1.5 py-0.5 rounded whitespace-nowrap z-10">
                                                    {box.name} ({Math.round(box.confidence * 100)}%)
                                                </span>
                                            </div>
                                        );
                                    })}

                                    {/* Bounding Boxes for Mistakes (Typos/Logical) */}
                                    {imgDimensions.width > 0 && result.mistakes?.map((mistake, i) => {
                                        if (!mistake.bbox || mistake.bbox.length < 4) return null;
                                        const scaleX = imgDimensions.width / imgDimensions.naturalWidth;
                                        const scaleY = imgDimensions.height / imgDimensions.naturalHeight;
                                        return (
                                            <div
                                                key={`mistake-${i}`}
                                                className="absolute border-2 border-red-500 bg-red-500/10"
                                                style={{
                                                    left: mistake.bbox[0] * scaleX,
                                                    top: mistake.bbox[1] * scaleY,
                                                    width: (mistake.bbox[2] - mistake.bbox[0]) * scaleX,
                                                    height: (mistake.bbox[3] - mistake.bbox[1]) * scaleY
                                                }}
                                            >
                                                <span className="absolute -bottom-6 left-0 bg-red-500 text-white text-[10px] px-1.5 py-0.5 rounded whitespace-nowrap z-10 font-bold">
                                                    MISTAKE: {mistake.found}
                                                </span>
                                            </div>
                                        );
                                    })}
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
                            <div className="flex items-center justify-between mb-4">
                                <h3 className="text-xl font-semibold">Analysis Report</h3>
                                <div className={`px-3 py-1 rounded-full text-sm font-bold flex items-center gap-1
                        ${result.confidence_score > 85 ? 'bg-green-500/20 text-green-400' : 'bg-red-500/20 text-red-400'}`}>
                                    {result.confidence_score > 85 ? <CheckCircle size={14} /> : <AlertTriangle size={14} />}
                                    {Math.floor(result.confidence_score)}% Trust Score
                                </div>
                            </div>

                            {/* Document Type Header */}
                            <div className="mb-6 p-4 bg-primary/10 border border-primary/20 rounded-xl">
                                <span className="text-xs font-bold text-primary uppercase tracking-tighter">Detected Category</span>
                                <h2 className="text-2xl font-bold text-white">{result.document_type || "General Document"}</h2>
                                <p className="text-sm text-gray-400 mt-1">Entity: <span className="text-gray-200 font-medium">{result.semantic_report?.primary_entity || "N/A"}</span></p>
                            </div>

                            <div className="space-y-6">
                                {/* ML Detections Summary */}
                                <div>
                                    <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-widest mb-3">Visual Elements Detected</h4>
                                    {result.detections?.length > 0 ? (
                                        <div className="flex flex-wrap gap-2">
                                            {result.detections.map((d, i) => (
                                                <span key={i} className="px-3 py-1 bg-white/5 border border-white/10 rounded-full text-xs text-gray-300">
                                                    {d.name}
                                                </span>
                                            ))}
                                        </div>
                                    ) : (
                                        <div className="text-sm text-gray-500 italic">No objects detected.</div>
                                    )}
                                </div>

                                {/* Mistakes & Corrections Table */}
                                <div>
                                    <h4 className="text-xs font-semibold text-red-400 uppercase tracking-widest mb-3">Mistakes & Corrections</h4>
                                    {result.mistakes && result.mistakes.length > 0 ? (
                                        <div className="space-y-3">
                                            {result.mistakes.map((mistake, i) => (
                                                <div key={i} className={`p-3 rounded-xl border ${mistake.severity === 'critical' ? 'bg-red-500/10 border-red-500/20' : 'bg-orange-500/10 border-orange-500/20'}`}>
                                                    <div className="flex justify-between items-start mb-2">
                                                        <span className="text-[10px] font-bold uppercase tracking-tight text-gray-400">{mistake.field}</span>
                                                        <span className={`text-[10px] px-1.5 py-0.5 rounded font-bold uppercase ${mistake.severity === 'critical' ? 'bg-red-500 text-white' : 'bg-orange-500 text-white'}`}>
                                                            {mistake.severity}
                                                        </span>
                                                    </div>

                                                    <div className="flex flex-col gap-1.5">
                                                        <div className="flex items-center gap-2">
                                                            <span className="text-xs text-gray-500 w-16">Found:</span>
                                                            <span className="text-sm text-red-400 font-medium bg-red-400/10 px-2 py-0.5 rounded truncate">{mistake.found}</span>
                                                        </div>
                                                        <div className="flex items-center gap-2">
                                                            <span className="text-xs text-gray-500 w-16">Expected:</span>
                                                            <span className="text-sm text-green-400 font-bold bg-green-400/10 px-2 py-0.5 rounded truncate">{mistake.expected}</span>
                                                        </div>
                                                    </div>

                                                    {mistake.reason && (
                                                        <p className="mt-2 text-[11px] text-gray-400 leading-relaxed italic">
                                                            {mistake.reason}
                                                        </p>
                                                    )}
                                                </div>
                                            ))}
                                        </div>
                                    ) : (
                                        <div className="flex items-center gap-2 p-3 bg-green-500/10 border border-green-500/20 rounded-xl">
                                            <CheckCircle size={16} className="text-green-400" />
                                            <span className="text-sm text-green-400">No mistakes detected.</span>
                                        </div>
                                    )}
                                </div>

                                {/* Semantic Flags */}
                                <div>
                                    <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-widest mb-3">Verification Logs</h4>
                                    {result.semantic_report?.flags?.length > 0 ? (
                                        <div className="space-y-1.5">
                                            {result.semantic_report.flags.map((flag, i) => (
                                                <div key={i} className="flex gap-2 text-[11px] text-gray-400 items-start">
                                                    <div className={`w-1 h-1 rounded-full mt-1.5 shrink-0 ${flag.includes('✓') ? 'bg-green-500' : flag.includes('✗') ? 'bg-red-500' : 'bg-primary'}`} />
                                                    {flag}
                                                </div>
                                            ))}
                                        </div>
                                    ) : (
                                        <div className="text-sm text-gray-500 italic">No logs available.</div>
                                    )}
                                </div>
                            </div>
                        </div>
                    </div>

                </div>
            )}
        </div>
    );
}
