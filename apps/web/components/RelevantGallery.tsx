"use client";
import React, { useEffect, useState, useCallback } from "react";
import Image from "next/image";

type MediaFile = { name: string; url: string; type: string };
type Category = { name: string; files: MediaFile[] };

export default function RelevantGallery() {
  const [cats, setCats] = useState<Category[] | null>(null);
  const [active, setActive] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [filter, setFilter] = useState<string>("");
  // Lightbox state
  const [lightboxOpen, setLightboxOpen] = useState(false);
  const [lightboxFiles, setLightboxFiles] = useState<MediaFile[]>([]);
  const [lightboxIndex, setLightboxIndex] = useState(0);
  const current = lightboxFiles[lightboxIndex] ?? null;

  useEffect(() => {
    let mounted = true;
    fetch('/api/relevant-ss')
      .then((r) => r.json())
      .then((data) => {
        if (!mounted) return;
        if (!data.success) {
          setError(data.error || 'Failed to load gallery');
          return;
        }
        setCats(data.categories);
        if (data.categories && data.categories.length) setActive(data.categories[0].name);
      })
      .catch(() => setError('Failed to fetch gallery API'));
    return () => { mounted = false };
  }, []);

  const openLightbox = useCallback((files: MediaFile[], index: number) => {
    setLightboxFiles(files);
    setLightboxIndex(index);
    setLightboxOpen(true);
    // trap scrolling
    document.body.style.overflow = 'hidden';
  }, []);

  const closeLightbox = useCallback(() => {
    setLightboxOpen(false);
    document.body.style.overflow = '';
  }, []);

  const prevLightbox = useCallback(() => {
    setLightboxIndex((i) => (i - 1 + lightboxFiles.length) % lightboxFiles.length);
  }, [lightboxFiles.length]);

  const nextLightbox = useCallback(() => {
    setLightboxIndex((i) => (i + 1) % lightboxFiles.length);
  }, [lightboxFiles.length]);

  // keyboard navigation for lightbox
  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (!lightboxOpen) return;
      if (e.key === 'Escape') closeLightbox();
      if (e.key === 'ArrowLeft') prevLightbox();
      if (e.key === 'ArrowRight') nextLightbox();
    }
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [lightboxOpen, closeLightbox, prevLightbox, nextLightbox]);

  if (error) return (
    <div className="max-w-6xl mx-auto p-6">
      <h2 className="text-2xl font-semibold text-white mb-3">Screenshots & Media</h2>
      <div className="bg-white/5 border border-white/10 rounded-lg p-4 text-sm text-yellow-200">{error}</div>
      <div className="mt-4 text-sm text-gray-300">If you don&apos;t see media, ensure files are in <code>/public/relevant_ss</code>.</div>
    </div>
  );

  if (!cats) return (
    <div className="max-w-6xl mx-auto p-6">
      <h2 className="text-2xl font-semibold text-white mb-3">Screenshots & Media</h2>
      <p className="text-gray-300">Loading gallery...</p>
    </div>
  );

  return (
    <div className="max-w-6xl mx-auto p-6">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-2xl font-semibold text-white">Screenshots & Media</h2>
        <div className="flex items-center gap-3">
          <input
            aria-label="Filter media"
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
            placeholder="Filter by filename..."
            className="px-3 py-2 rounded-md bg-white/5 text-gray-200 placeholder:text-gray-400"
          />
        </div>
      </div>

      <div className="flex gap-2 mb-6 flex-wrap">
        {cats.map((c) => (
          <button
            key={c.name}
            onClick={() => setActive(c.name)}
            className={`px-3 py-1 rounded-full text-sm font-medium ${active === c.name ? 'bg-purple-600 text-white' : 'bg-white/5 text-gray-200'}`}>
            {c.name} <span className="text-xs text-gray-300 ml-1">({c.files.length})</span>
          </button>
        ))}
      </div>

      <div>
        {cats.map((c) => {
          const visible = active === c.name;
          const files = c.files.filter((f) => f.name.toLowerCase().includes(filter.toLowerCase()));
          return (
            <div key={c.name} style={{ display: visible ? 'block' : 'none' }}>
              <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
                {files.map((f, idx) => (
                  <div
                    key={f.url}
                    className="relative bg-white/5 rounded-lg overflow-hidden border border-white/10 hover:scale-[1.02] transform transition-shadow duration-150 shadow-sm hover:shadow-lg cursor-pointer"
                    onClick={() => openLightbox(files, idx)}
                    role="button"
                    tabIndex={0}
                    onKeyDown={(e) => { if (e.key === 'Enter') openLightbox(files, idx); }}
                  >
                    <div className="w-full h-48 bg-black flex items-center justify-center">
                      {/(mp4|mov|avi|mkv)$/i.test(f.name) ? (
                        <video
                          src={f.url}
                          className="w-full h-full object-cover"
                          preload="metadata"
                          playsInline
                          muted
                        />
                      ) : (
                        <img src={f.url} alt={f.name} className="w-full h-full object-cover" loading="lazy" />
                      )}
                    </div>
                    <div className="p-2 text-sm text-gray-300 truncate">{f.name}</div>
                    <div className="absolute top-2 right-2 text-xs text-white/90 bg-black/40 px-2 py-1 rounded">{f.type?.toUpperCase()}</div>
                  </div>
                ))}
                {files.length === 0 && (
                  <div className="text-gray-400 p-6">No media match the filter.</div>
                )}
              </div>
            </div>
          );
        })}
      {/* Lightbox modal */}
      {lightboxOpen && current && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
          <button className="absolute top-6 right-6 text-white text-2xl" onClick={closeLightbox} aria-label="Close">✕</button>
          <button className="absolute left-6 top-1/2 -translate-y-1/2 text-white text-3xl" onClick={prevLightbox} aria-label="Previous">‹</button>
          <div className="max-w-5xl max-h-[80vh] w-full bg-black rounded">
            <div className="w-full h-full flex items-center justify-center">
              {/(mp4|mov|avi|mkv)$/i.test(current.name || '') ? (
                <video controls className="max-w-full max-h-[80vh]">
                  <source src={current.url || ''} />
                </video>
              ) : (
                <div className="w-full h-full flex items-center justify-center">
                  <Image src={current.url || ''} alt={current.name || ''} width={1600} height={900} className="max-w-full max-h-[80vh] object-contain" />
                </div>
              )}
            </div>
            <div className="p-3 text-sm text-gray-200 text-center">{current.name}</div>
          </div>
          <button className="absolute right-6 top-1/2 -translate-y-1/2 text-white text-3xl" onClick={nextLightbox} aria-label="Next">›</button>
        </div>
      )}
        </div>
    </div>
  );
}
