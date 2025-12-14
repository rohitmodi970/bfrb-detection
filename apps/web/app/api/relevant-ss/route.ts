import { readdirSync, statSync } from 'fs';
import { join } from 'path';
import { NextResponse } from 'next/server';

const PUBLIC_DIR = process.cwd();
const REL_PATH = 'public/relevant_ss';

function isMediaFile(name: string) {
  return /\.(png|jpe?g|gif|webp|svg|mp4|mov|avi|mkv)$/i.test(name);
}

export async function GET() {
  try {
    const base = join(PUBLIC_DIR, REL_PATH);
    const items = readdirSync(base, { withFileTypes: true });

    const categories: Array<{ name: string; files: Array<{ name: string; url: string; type: string }> }> = [];

    // files at root
    const rootFiles = items
      .filter((d) => d.isFile() && isMediaFile(d.name))
      .map((d) => ({ name: d.name, url: `/relevant_ss/${d.name}`, type: d.name.split('.').pop() || 'file' }));
    if (rootFiles.length) categories.push({ name: 'root', files: rootFiles });

    // directories as categories
    for (const dirent of items.filter((d) => d.isDirectory())) {
      const dirPath = join(base, dirent.name);
      const files = readdirSync(dirPath, { withFileTypes: true })
        .filter((f) => f.isFile() && isMediaFile(f.name))
        .map((f) => ({ name: f.name, url: `/relevant_ss/${dirent.name}/${f.name}`, type: f.name.split('.').pop() || 'file' }));
      if (files.length) categories.push({ name: dirent.name, files });
    }

    return NextResponse.json({ success: true, categories });
  } catch (err) {
    return NextResponse.json({ success: false, error: String(err) }, { status: 500 });
  }
}
