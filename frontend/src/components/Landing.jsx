import { motion } from 'framer-motion';

export default function Landing({ onStart }) {
    return (
        <div className="min-h-[90vh] flex flex-col items-center justify-center relative overflow-hidden">
            {/* Background Elements */}
            <div className="absolute inset-0 z-0">
                <div className="absolute top-1/4 left-1/4 w-96 h-96 bg-primary/20 rounded-full blur-[128px]" />
                <div className="absolute bottom-1/4 right-1/4 w-96 h-96 bg-purple-600/20 rounded-full blur-[128px]" />
            </div>

            <div className="z-10 text-center px-4 max-w-4xl mx-auto">
                <motion.div
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.8 }}
                >
                    <span className="px-3 py-1 rounded-full border border-primary/30 bg-primary/10 text-primary text-sm font-medium tracking-wide mb-6 inline-block">
                        AI-POWERED FORENSICS
                    </span>
                    <h1 className="text-5xl md:text-7xl font-bold mb-6 tracking-tight leading-tight">
                        Detect Document <span className="text-transparent bg-clip-text bg-gradient-to-r from-primary to-purple-400">Forgery</span> with Precision.
                    </h1>
                    <p className="text-lg md:text-xl text-gray-400 mb-10 max-w-2xl mx-auto leading-relaxed">
                        Advanced Error Level Analysis (ELA) combined with semantic AI to uncover hidden manipulations, copy-paste edits, and textual inconsistencies in seconds.
                    </p>

                    <div className="flex flex-col sm:flex-row gap-4 justify-center items-center">
                        <button
                            onClick={onStart}
                            className="px-8 py-4 bg-primary hover:bg-primary/90 text-white rounded-xl font-semibold shadow-lg shadow-primary/30 transition-all hover:scale-105 active:scale-95"
                        >
                            Start Analysis
                        </button>
                        <button className="px-8 py-4 bg-white/5 hover:bg-white/10 text-white rounded-xl font-semibold border border-white/10 transition-all">
                            View Demo
                        </button>
                    </div>
                </motion.div>

                {/* Feature Grid */}
                <motion.div
                    initial={{ opacity: 0, y: 40 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.4, duration: 0.8 }}
                    className="grid grid-cols-1 md:grid-cols-3 gap-6 mt-20 text-left"
                >
                    {['Error Level Analysis', 'Semantic Validation', 'Automated Correction'].map((feature, i) => (
                        <div key={i} className="glass-panel p-6 rounded-2xl hover:bg-white/5 transition-colors group">
                            <div className="w-12 h-12 rounded-lg bg-gradient-to-br from-primary/20 to-purple-500/20 mb-4 flex items-center justify-center group-hover:scale-110 transition-transform">
                                <div className="w-6 h-6 bg-primary rounded-sm" />
                            </div>
                            <h3 className="font-semibold text-lg mb-2">{feature}</h3>
                            <p className="text-gray-400 text-sm">
                                State-of-the-art algorithms designed to catch even the most subtle modifications.
                            </p>
                        </div>
                    ))}
                </motion.div>
            </div>
        </div>
    );
}
