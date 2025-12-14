"use client";
import React, { useState, useRef, useEffect } from "react";
import Link from 'next/link';
import { Upload, ArrowLeft, Play, Video, Filter, Loader2, ChevronDown, ChevronUp, CheckCircle2, AlertCircle, Layers, Settings2, Film } from "lucide-react";

export default function GestureVisualizerPage() {
  type Sequence = { subject: string; gesture: string; behavior: string; phase: string; frame_count: number };
  type SequencesResponse = { sequences: Sequence[]; total_sequences: number };
  type Filters = { subject: string; gesture: string; behavior: string; phase: string; orientation: string; framerate: number };

  const [file, setFile] = useState<File | null>(null);
  const [fileName, setFileName] = useState<string>('');
  const [loading, setLoading] = useState<boolean>(false);
  const [rendering, setRendering] = useState<boolean>(false);
  const [sequences, setSequences] = useState<Sequence[]>([]);
  const [selectedIndex, setSelectedIndex] = useState<number>(0);
  const [videoUrl, setVideoUrl] = useState<string | null>(null);
  const videoRef = useRef<HTMLVideoElement>(null);
  const API_URL = process.env.NEXT_PUBLIC_API_URL ? process.env.NEXT_PUBLIC_API_URL.replace(/\/$/, '') : 'http://localhost:5000';
  const [error, setError] = useState<string | null>(null);
  const [status, setStatus] = useState<string | null>(null);
  const [showFilters, setShowFilters] = useState<boolean>(false);
  const [dragOver, setDragOver] = useState<boolean>(false);

  const [filters, setFilters] = useState<Filters>({
    subject: '', gesture: '', behavior: '', phase: '', orientation: '', framerate: 10
  });

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      setFile(e.target.files[0]);
      setFileName(e.target.files[0].name);
      setError(null);
      setSequences([]);
      setVideoUrl(null);
      setStatus("CSV file selected. Click 'Load Sequences' to continue.");
    }
  };

  const handleDrop = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setDragOver(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      const droppedFile = e.dataTransfer.files[0];
      if (droppedFile.name.endsWith('.csv')) {
        setFile(droppedFile);
        setFileName(droppedFile.name);
        setError(null);
        setSequences([]);
        setVideoUrl(null);
        setStatus("CSV file selected. Click 'Load Sequences' to continue.");
      } else {
        setError('Please upload a CSV file');
      }
    }
  };

  const handleDragOver = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setDragOver(true);
  };

  const getFormData = (): FormData => {
    const formData = new FormData();
    if (!file) {
      throw new Error('Please select a CSV file');
    }

    formData.append('file', file as File);
    if (filters.subject) formData.append('subject', filters.subject);
    if (filters.gesture) formData.append('gesture', filters.gesture);
    if (filters.behavior) formData.append('behavior', filters.behavior);
    if (filters.phase) formData.append('phase', filters.phase);
    if (filters.orientation) formData.append('orientation', filters.orientation);

    return formData;
  };

  const getSequences = async () => {
    try {
      setLoading(true);
      setError(null);
      setStatus('Loading sequences...');
      setVideoUrl(null);

      const formData = getFormData();

      const response = await fetch(`${API_URL}/sequences`, {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) {
        const errorData: unknown = await response.json().catch(() => null);
        let errMsg = 'Failed to get sequences';
        if (errorData && typeof errorData === 'object' && 'error' in errorData) {
          errMsg = (errorData as { error?: string }).error || errMsg;
        }
        throw new Error(errMsg);
      }

      const data: SequencesResponse = await response.json();
      setSequences(data.sequences || []);
      setSelectedIndex(0);
      setStatus(`Found ${data.total_sequences} sequence(s)`);

    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : String(err);
      setError(msg || 'Error connecting to API. Please ensure the server is running.');
      setSequences([]);
    } finally {
      setLoading(false);
    }
  };

  const renderVideo = async () => {
    try {
      setRendering(true);
      setError(null);
      setStatus('Rendering video... This may take several minutes.');
      setVideoUrl(null);

      const formData = getFormData();
      formData.append('framerate', String(filters.framerate || 10));
      formData.append('sequence_index', String(selectedIndex));
      formData.append('use_cache', 'true');

      const response = await fetch(`${API_URL}/render`, {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) {
        const errorData: unknown = await response.json().catch(() => null);
        console.error('Full error details:', errorData);
        let errMsg = 'Failed to render video';
        if (errorData && typeof errorData === 'object' && 'error' in errorData) {
          errMsg = (errorData as { error?: string }).error || errMsg;
        }
        throw new Error(errMsg);
      }

      const blob = await response.blob();
      const url = URL.createObjectURL(blob);

      // revoke previous blob URL if present
      if (videoUrl && videoUrl.startsWith('blob:')) URL.revokeObjectURL(videoUrl);

      setVideoUrl(url);
      setStatus('Video rendered successfully!');

      // Auto-play video when ready
      setTimeout(() => {
        if (videoRef.current) {
          videoRef.current.load();
          videoRef.current.play().catch(() => {});
        }
      }, 100);

    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : String(err);
      setError(msg || 'Error rendering video');
    } finally {
      setRendering(false);
    }
  };

  useEffect(() => {
    return () => {
      if (videoUrl && videoUrl.startsWith('blob:')) {
        URL.revokeObjectURL(videoUrl);
      }
    };
  }, [videoUrl]);

  const clearFilters = () => setFilters({ subject: '', gesture: '', behavior: '', phase: '', orientation: '', framerate: 10 });

  const activeFilters = Object.entries(filters).filter(([k, v]) => v && k !== 'framerate').length;

  return (
    <div className="min-h-screen bg-neutral-950 text-white">
      {/* Header */}
      <header className="border-b border-neutral-900">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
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

      <main className="max-w-7xl mx-auto px-6 py-12">
        {/* Title */}
        <div className="mb-10">
          <div className="inline-flex items-center gap-2 px-3 py-1.5 bg-neutral-900 border border-neutral-800 rounded-full text-sm text-neutral-400 mb-4">
            <Film className="w-3.5 h-3.5" />
            3D Visualization
          </div>
          <h1 className="text-4xl font-bold mb-2">Gesture Visualizer</h1>
          <p className="text-neutral-500">Render quaternion data as 3D hand movement videos</p>
        </div>

        <div className="grid lg:grid-cols-3 gap-8">
          {/* Left Panel */}
          <div className="space-y-5">
            {/* Upload */}
            <div className="p-5 bg-neutral-900 border border-neutral-800 rounded-xl">
              <h3 className="font-semibold mb-4 flex items-center gap-2">
                <Upload className="w-4 h-4 text-neutral-500" />
                Upload Data
              </h3>
              <div
                onDrop={handleDrop}
                onDragOver={handleDragOver}
                onDragLeave={() => setDragOver(false)}
                className={`relative border-2 border-dashed rounded-xl p-6 text-center transition-all cursor-pointer ${
                  dragOver ? 'border-cyan-500 bg-cyan-500/5' : file ? 'border-emerald-500/50 bg-emerald-500/5' : 'border-neutral-800 hover:border-neutral-700'
                }`}
              >
                <input type="file" accept=".csv" onChange={handleFileChange} className="absolute inset-0 w-full h-full opacity-0 cursor-pointer" />
                {file ? (
                  <div>
                    <CheckCircle2 className="w-8 h-8 mx-auto mb-2 text-emerald-400" />
                    <p className="text-sm font-medium text-emerald-400 truncate">{fileName}</p>
                  </div>
                ) : (
                  <div>
                    <Upload className="w-8 h-8 mx-auto mb-2 text-neutral-600" />
                    <p className="text-sm text-neutral-500">Drop CSV or click</p>
                  </div>
                )}
              </div>
              <button
                onClick={getSequences}
                disabled={!file || loading}
                className={`w-full mt-4 py-3 rounded-xl font-medium flex items-center justify-center gap-2 transition-all ${
                  !file || loading ? 'bg-neutral-800 text-neutral-600 cursor-not-allowed' : 'bg-gradient-to-r from-cyan-500 to-blue-500 text-white hover:shadow-lg hover:shadow-cyan-500/20'
                }`}
              >
                {loading ? <><Loader2 className="w-4 h-4 animate-spin" /> Loading...</> : <><Layers className="w-4 h-4" /> Load Sequences</>}
              </button>
            </div>

            {/* Filters */}
            <div className="bg-neutral-900 border border-neutral-800 rounded-xl overflow-hidden">
              <button onClick={() => setShowFilters(!showFilters)} className="w-full p-4 flex items-center justify-between hover:bg-neutral-800/50 transition-colors">
                <span className="font-semibold flex items-center gap-2">
                  <Filter className="w-4 h-4 text-neutral-500" />
                  Filters
                  {activeFilters > 0 && <span className="px-2 py-0.5 bg-cyan-500/20 text-cyan-400 text-xs rounded-full">{activeFilters}</span>}
                </span>
                {showFilters ? <ChevronUp className="w-4 h-4 text-neutral-500" /> : <ChevronDown className="w-4 h-4 text-neutral-500" />}
              </button>
              {showFilters && (
                <div className="p-4 pt-0 space-y-3 border-t border-neutral-800">
                  {(['subject', 'gesture', 'behavior', 'phase'] as Array<keyof Filters>).map((field) => (
                    <div key={field}>
                      <label className="block text-xs text-neutral-500 uppercase tracking-wider mb-1.5">{field}</label>
                      <input
                        type="text"
                        value={filters[field] as string}
                        onChange={(e) => setFilters({ ...filters, [field]: e.target.value })}
                        placeholder={`Filter by ${field}`}
                        className="w-full px-3 py-2 bg-neutral-800 border border-neutral-700 rounded-lg text-sm focus:outline-none focus:border-cyan-500 transition-colors"
                      />
                    </div>
                  ))}
                  <div>
                    <label className="block text-xs text-neutral-500 uppercase tracking-wider mb-1.5">Framerate</label>
                    <input
                      type="number"
                      value={filters.framerate}
                      onChange={(e) => setFilters({ ...filters, framerate: parseInt(e.target.value) || 10 })}
                      min="1" max="60"
                      className="w-full px-3 py-2 bg-neutral-800 border border-neutral-700 rounded-lg text-sm focus:outline-none focus:border-cyan-500 transition-colors"
                    />
                  </div>
                  <button onClick={clearFilters} className="w-full py-2 text-sm text-neutral-400 hover:text-white border border-neutral-700 rounded-lg hover:border-neutral-600 transition-colors">
                    Clear All
                  </button>
                </div>
              )}
            </div>

            {/* Render Settings */}
            <div className="p-4 bg-neutral-900/50 border border-neutral-800 rounded-xl">
              <h4 className="text-xs text-neutral-500 uppercase tracking-wider mb-2 flex items-center gap-2">
                <Settings2 className="w-3.5 h-3.5" /> Render Info
              </h4>
              <div className="space-y-1 text-sm text-neutral-400">
                <p>• Quaternion → 3D rotation</p>
                <p>• Accelerometer overlay</p>
                <p>• Frame-by-frame animation</p>
              </div>
            </div>
          </div>

          {/* Right Panel */}
          <div className="lg:col-span-2 space-y-5">
            {/* Status */}
            {status && !error && (
              <div className="flex items-center gap-3 p-4 bg-cyan-500/10 border border-cyan-500/20 rounded-xl">
                <div className="w-2 h-2 bg-cyan-400 rounded-full animate-pulse" />
                <p className="text-sm text-cyan-300">{status}</p>
              </div>
            )}
            {error && (
              <div className="flex items-start gap-3 p-4 bg-red-500/10 border border-red-500/20 rounded-xl">
                <AlertCircle className="w-5 h-5 text-red-400 shrink-0" />
                <p className="text-sm text-red-300">{error}</p>
              </div>
            )}

            {/* Sequences */}
            {sequences.length > 0 && (
              <div className="bg-neutral-900 border border-neutral-800 rounded-xl">
                <div className="p-5 border-b border-neutral-800 flex items-center justify-between">
                  <h3 className="font-semibold">Sequences <span className="text-neutral-500 font-normal">({sequences.length})</span></h3>
                  <button
                    onClick={renderVideo}
                    disabled={rendering}
                    className={`px-5 py-2 rounded-lg font-medium flex items-center gap-2 transition-all ${
                      rendering ? 'bg-neutral-800 text-neutral-500' : 'bg-gradient-to-r from-violet-500 to-purple-500 text-white hover:shadow-lg hover:shadow-violet-500/20'
                    }`}
                  >
                    {rendering ? <><Loader2 className="w-4 h-4 animate-spin" /> Rendering...</> : <><Play className="w-4 h-4" /> Render Selected</>}
                  </button>
                </div>
                <div className="max-h-80 overflow-y-auto">
                  {sequences.map((seq, i) => (
                    <div
                      key={i}
                      onClick={() => setSelectedIndex(i)}
                      className={`p-4 border-b border-neutral-800/50 cursor-pointer transition-all ${
                        selectedIndex === i ? 'bg-cyan-500/10 border-l-2 border-l-cyan-500' : 'hover:bg-neutral-800/50 border-l-2 border-l-transparent'
                      }`}
                    >
                      <div className="flex items-center justify-between mb-2">
                        <span className="font-medium">Sequence {i}</span>
                        <span className="text-xs text-neutral-500">{seq.frame_count} frames</span>
                      </div>
                      <div className="grid grid-cols-2 gap-x-4 gap-y-1 text-sm">
                        <div className="flex gap-2"><span className="text-neutral-500">Subject:</span><span className="text-neutral-300 truncate">{seq.subject}</span></div>
                        <div className="flex gap-2"><span className="text-neutral-500">Gesture:</span><span className="text-cyan-400">{seq.gesture}</span></div>
                        <div className="flex gap-2"><span className="text-neutral-500">Behavior:</span><span className="text-neutral-300">{seq.behavior}</span></div>
                        <div className="flex gap-2"><span className="text-neutral-500">Phase:</span><span className="text-neutral-300">{seq.phase}</span></div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Video Player */}
            {videoUrl && (
              <div className="bg-neutral-900 border border-neutral-800 rounded-xl overflow-hidden">
                <div className="p-4 border-b border-neutral-800 flex items-center gap-2">
                  <Video className="w-4 h-4 text-violet-400" />
                  <span className="font-semibold">Rendered Output</span>
                </div>
                <div className="aspect-video bg-neutral-950 flex items-center justify-center">
                  {videoUrl.startsWith('blob:') ? (
                    <video ref={videoRef} src={videoUrl} controls className="w-full h-full object-contain" />
                  ) : (
                    <div className="text-center">
                      <div className="w-20 h-20 mx-auto mb-4 rounded-2xl bg-gradient-to-br from-violet-500/20 to-purple-500/20 flex items-center justify-center">
                        <Play className="w-10 h-10 text-violet-400" />
                      </div>
                      <p className="text-neutral-500 text-sm">Video rendered successfully</p>
                      <p className="text-xs text-neutral-600 mt-1">In production, video would play here</p>
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* Empty State */}
            {!loading && sequences.length === 0 && !videoUrl && (
              <div className="h-80 flex items-center justify-center border border-neutral-800 border-dashed rounded-xl">
                <div className="text-center px-8">
                  <div className="w-16 h-16 mx-auto mb-4 rounded-2xl bg-neutral-900 flex items-center justify-center">
                    <Film className="w-8 h-8 text-neutral-700" />
                  </div>
                  <p className="text-neutral-500 mb-1">No sequences loaded</p>
                  <p className="text-sm text-neutral-600">Upload a CSV and load sequences to get started</p>
                </div>
              </div>
            )}
          </div>
        </div>
      </main>
    </div>
  );
}