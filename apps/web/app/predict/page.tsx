"use client"
import React, { useState } from "react";
import Link from 'next/link';
import { Upload, ArrowLeft, Zap, FileText, AlertCircle, CheckCircle2, BarChart3, Activity, Clock, ChevronRight } from "lucide-react";

export default function PredictPage() {
  const [file, setFile] = useState<File | null>(null);
  const [fileName, setFileName] = useState<string>('');
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [dragOver, setDragOver] = useState<boolean>(false);
  
  // Mock result for demo
  type Prediction = { sequence_id: string; predicted_gesture: string; confidence: number };
  type Result = {
    summary: {
      total_sequences: number;
      average_confidence: number;
      gesture_distribution: Record<string, number>;
    };
    predictions: Prediction[];
  };

  const [result, setResult] = useState<Result | null>(null);

  const handleFile = (f: File | null) => {
    if (f && f.name.endsWith('.csv')) {
      setFile(f);
      setFileName(f.name);
      setError(null);
    } else {
      setError('Please upload a CSV file');
    }
  };

  const handleDrop = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setDragOver(false);
    if (e.dataTransfer.files?.[0]) handleFile(e.dataTransfer.files[0]);
  };

  const handleSubmit = async () => {
    if (!file) { setError('Please select a file first'); return; }
    setLoading(true);
    setError(null);
    // Prepare form data and POST to backend prediction endpoint
    try {
      const form = new FormData();
      form.append('file', file as File, fileName || (file as File).name);

      // URL of backend prediction endpoint (adjust if needed)
      const url = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:5000/predict';

      const res = await fetch(url, {
        method: 'POST',
        body: form,
      });

      if (!res.ok) {
        const text = await res.text();
        throw new Error(text || `Server returned ${res.status}`);
      }

      const data = await res.json();

      // Backend returns schema: { success: True, num_sequences, predictions: [...], summary: { total_sequences, gesture_distribution, average_confidence } }
      if (!res.ok) {
        const text = (data && data.error) ? data.error : `Server returned ${res.status}`;
        throw new Error(text);
      }

      if (data && data.success === false) {
        throw new Error(data.error || 'Prediction failed');
      }

      if (data && Array.isArray(data.predictions) && data.summary) {
        setResult({ predictions: data.predictions, summary: data.summary });
      } else {
        throw new Error('Unexpected response shape from prediction API');
      }
    } catch (err: unknown) {
      console.error('Prediction error', err);
      const msg = err instanceof Error ? err.message : String(err);
      setError(msg || 'Prediction failed');
    } finally {
      setLoading(false);
    }
  };

  const gestureColors: Record<string, string> = {
    'Hair Pulling': 'from-rose-500 to-pink-500',
    'Nail Biting': 'from-violet-500 to-purple-500',
    'Skin Picking': 'from-amber-500 to-orange-500',
    'Face Touching': 'from-cyan-500 to-blue-500'
  };

  return (
    <div className="min-h-screen bg-neutral-950 text-white">
      {/* Header */}
      <header className="border-b border-neutral-900">
        <div className="max-w-6xl mx-auto px-6 py-4 flex items-center justify-between">
          <Link href="/" className="flex items-center gap-3 text-neutral-400 hover:text-white transition-colors">
            <ArrowLeft className="w-4 h-4" />
            <span className="text-sm">Back to Home</span>
          </Link>
          <div className="flex items-center gap-2">
            <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-cyan-400 to-blue-500" />
            <span className="font-semibold text-sm">BFRB Detection</span>
          </div>
        </div>
      </header>

      <main className="max-w-6xl mx-auto px-6 py-12">
        {/* Title */}
        <div className="mb-10">
          <div className="inline-flex items-center gap-2 px-3 py-1.5 bg-neutral-900 border border-neutral-800 rounded-full text-sm text-neutral-400 mb-4">
            <Activity className="w-3.5 h-3.5" />
            Model Inference
          </div>
          <h1 className="text-4xl font-bold mb-2">Prediction Tool</h1>
          <p className="text-neutral-500">Upload smartwatch sensor data (CSV) to detect BFRB patterns</p>
        </div>

        <div className="grid lg:grid-cols-5 gap-8">
          {/* Upload Section */}
          <div className="lg:col-span-2">
            <div className="sticky top-8 space-y-6">
              {/* Drop Zone */}
              <div
                onDrop={handleDrop}
                onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
                onDragLeave={() => setDragOver(false)}
                className={`relative border-2 border-dashed rounded-2xl p-8 text-center transition-all cursor-pointer ${
                  dragOver 
                    ? 'border-cyan-500 bg-cyan-500/5' 
                    : file 
                      ? 'border-emerald-500/50 bg-emerald-500/5' 
                      : 'border-neutral-800 hover:border-neutral-700 bg-neutral-900/50'
                }`}
              >
                <input
                  type="file"
                  accept=".csv"
                  onChange={(e) => e.target.files?.[0] && handleFile(e.target.files[0])}
                  className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
                />
                
                {file ? (
                  <div>
                    <div className="w-14 h-14 mx-auto mb-4 rounded-xl bg-emerald-500/10 flex items-center justify-center">
                      <CheckCircle2 className="w-7 h-7 text-emerald-400" />
                    </div>
                    <p className="font-semibold text-emerald-400 mb-1">File Ready</p>
                    <p className="text-sm text-neutral-400 truncate max-w-xs mx-auto">{fileName}</p>
                    <p className="text-xs text-neutral-600 mt-3">Click or drop to change</p>
                  </div>
                ) : (
                  <div>
                    <div className="w-14 h-14 mx-auto mb-4 rounded-xl bg-neutral-800 flex items-center justify-center">
                      <Upload className="w-7 h-7 text-neutral-500" />
                    </div>
                    <p className="font-semibold mb-1">Drop your CSV here</p>
                    <p className="text-sm text-neutral-500">or click to browse</p>
                    <p className="text-xs text-neutral-600 mt-3">Sensor data in CSV format</p>
                  </div>
                )}
              </div>

              {/* Submit Button */}
              <button
                onClick={handleSubmit}
                disabled={loading || !file}
                className={`w-full py-4 rounded-xl font-semibold flex items-center justify-center gap-2 transition-all ${
                  loading || !file
                    ? 'bg-neutral-800 text-neutral-500 cursor-not-allowed'
                    : 'bg-gradient-to-r from-cyan-500 to-blue-500 text-white hover:shadow-lg hover:shadow-cyan-500/20'
                }`}
              >
                {loading ? (
                  <>
                    <div className="w-5 h-5 border-2 border-neutral-600 border-t-white rounded-full animate-spin" />
                    Processing...
                  </>
                ) : (
                  <>
                    <Zap className="w-5 h-5" />
                    Run Prediction
                  </>
                )}
              </button>

              {/* Error */}
              {error && (
                <div className="flex items-start gap-3 p-4 bg-red-500/10 border border-red-500/20 rounded-xl">
                  <AlertCircle className="w-5 h-5 text-red-400 shrink-0 mt-0.5" />
                  <p className="text-sm text-red-300">{error}</p>
                </div>
              )}

              {/* Info Card */}
              <div className="p-5 bg-neutral-900/50 border border-neutral-800 rounded-xl">
                <h3 className="font-semibold text-sm mb-3 flex items-center gap-2">
                  <FileText className="w-4 h-4 text-neutral-500" />
                  Expected Format
                </h3>
                <div className="space-y-2 text-xs text-neutral-500">
                  <p>• IMU data (ax, ay, az)</p>
                  <p>• Quaternion orientation</p>
                  <p>• Time-of-Flight readings</p>
                  <p>• Thermal sensor data (8×8)</p>
                </div>
              </div>
            </div>
          </div>

          {/* Results Section */}
          <div className="lg:col-span-3">
            {!result ? (
              <div className="h-full min-h-96 flex items-center justify-center border border-neutral-800 border-dashed rounded-2xl">
                <div className="text-center px-8">
                  <div className="w-16 h-16 mx-auto mb-4 rounded-2xl bg-neutral-900 flex items-center justify-center">
                    <BarChart3 className="w-8 h-8 text-neutral-700" />
                  </div>
                  <p className="text-neutral-500 mb-2">No results yet</p>
                  <p className="text-sm text-neutral-600">Upload a CSV file and run prediction to see results</p>
                </div>
              </div>
            ) : (
              <div className="space-y-6">
                {/* Summary Stats */}
                <div className="grid grid-cols-3 gap-4">
                  <div className="p-5 bg-neutral-900 border border-neutral-800 rounded-xl">
                    <div className="flex items-center gap-2 text-neutral-500 text-sm mb-2">
                      <Activity className="w-4 h-4" />
                      Sequences
                    </div>
                    <p className="text-3xl font-bold">{result.summary.total_sequences}</p>
                  </div>
                  <div className="p-5 bg-neutral-900 border border-neutral-800 rounded-xl">
                    <div className="flex items-center gap-2 text-neutral-500 text-sm mb-2">
                      <Zap className="w-4 h-4" />
                      Confidence
                    </div>
                    <p className="text-3xl font-bold text-cyan-400">{(result.summary.average_confidence * 100).toFixed(1)}%</p>
                  </div>
                  <div className="p-5 bg-neutral-900 border border-neutral-800 rounded-xl">
                    <div className="flex items-center gap-2 text-neutral-500 text-sm mb-2">
                      <Clock className="w-4 h-4" />
                      Behaviors
                    </div>
                    <p className="text-3xl font-bold">{Object.keys(result.summary.gesture_distribution).length}</p>
                  </div>
                </div>

                {/* Distribution */}
                <div className="p-6 bg-neutral-900 border border-neutral-800 rounded-xl">
                  <h3 className="font-semibold mb-5">Behavior Distribution</h3>
                  <div className="space-y-4">
                    {Object.entries(result.summary.gesture_distribution).map(([gesture, count]) => {
                      const total = Object.values(result.summary.gesture_distribution).reduce((a, b) => a + b, 0);
                      const pct = (count / total) * 100;
                      return (
                        <div key={gesture}>
                          <div className="flex items-center justify-between text-sm mb-2">
                            <span className="text-neutral-300">{gesture}</span>
                            <span className="text-neutral-500">{count} ({pct.toFixed(0)}%)</span>
                          </div>
                          <div className="h-2 bg-neutral-800 rounded-full overflow-hidden">
                            <div 
                              className={`h-full bg-gradient-to-r ${gestureColors[gesture] || 'from-neutral-500 to-neutral-400'} rounded-full transition-all duration-500`}
                              style={{ width: `${pct}%` }}
                            />
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>

                {/* Predictions Table */}
                <div className="bg-neutral-900 border border-neutral-800 rounded-xl overflow-hidden">
                  <div className="p-5 border-b border-neutral-800">
                    <h3 className="font-semibold">Detailed Predictions</h3>
                  </div>
                  <div className="overflow-x-auto">
                    <table className="w-full">
                      <thead>
                        <tr className="bg-neutral-800/50">
                          <th className="text-left text-xs text-neutral-500 font-medium uppercase tracking-wider py-3 px-5">ID</th>
                          <th className="text-left text-xs text-neutral-500 font-medium uppercase tracking-wider py-3 px-5">Behavior</th>
                          <th className="text-left text-xs text-neutral-500 font-medium uppercase tracking-wider py-3 px-5">Confidence</th>
                        </tr>
                      </thead>
                      <tbody>
                        {result.predictions.map((pred) => (
                          <tr key={pred.sequence_id} className="border-t border-neutral-800/50 hover:bg-neutral-800/30 transition-colors">
                            <td className="py-4 px-5">
                              <span className="text-sm font-mono text-neutral-400">{pred.sequence_id}</span>
                            </td>
                            <td className="py-4 px-5">
                              <span className={`inline-flex items-center gap-2 px-3 py-1 rounded-full text-sm bg-gradient-to-r ${gestureColors[pred.predicted_gesture] || 'from-neutral-600 to-neutral-500'} bg-opacity-10`}>
                                <span className={`w-2 h-2 rounded-full bg-gradient-to-r ${gestureColors[pred.predicted_gesture]}`} />
                                {pred.predicted_gesture}
                              </span>
                            </td>
                            <td className="py-4 px-5">
                              <div className="flex items-center gap-3">
                                <div className="w-24 h-1.5 bg-neutral-800 rounded-full overflow-hidden">
                                  <div 
                                    className="h-full bg-cyan-500 rounded-full"
                                    style={{ width: `${pred.confidence * 100}%` }}
                                  />
                                </div>
                                <span className="text-sm font-medium text-cyan-400 w-14">
                                  {(pred.confidence * 100).toFixed(1)}%
                                </span>
                              </div>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                  <div className="p-4 border-t border-neutral-800 text-center">
                    <button className="text-sm text-neutral-500 hover:text-cyan-400 transition-colors inline-flex items-center gap-1">
                      View all {result.summary.total_sequences} predictions
                      <ChevronRight className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      </main>
    </div>
  );
}