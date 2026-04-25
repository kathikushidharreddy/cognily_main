import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Upload, FileArchive } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { toast } from 'sonner';
import { uploadBulkZip } from '@/lib/apiClient';

export default function BulkUploadPage() {
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const navigate = useNavigate();

  const selectZip = () => {
    const input = document.createElement('input');
    input.type = 'file';
    input.accept = '.zip';
    input.onchange = (e) => {
      const target = e.target as HTMLInputElement;
      const selected = target.files?.[0];
      if (!selected) return;
      if (!selected.name.toLowerCase().endsWith('.zip')) {
        toast.error('Only ZIP archives are supported for bulk upload');
        return;
      }
      setFile(selected);
    };
    input.click();
  };

  const handleUpload = async () => {
    if (!file) {
      toast.error('Select a ZIP file first');
      return;
    }

    setUploading(true);
    try {
      const res = await uploadBulkZip(file);
      toast.success(`Bulk upload complete. Extracted ${res.questions_created} questions`);
      navigate('/question-bank');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Bulk upload failed');
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="page-container animate-fade-in">
      <div>
        <h1 className="page-title">Bulk Upload</h1>
        <p className="page-subtitle">Upload a ZIP archive containing DOCX files for bulk question extraction.</p>
      </div>

      <div
        className="border-2 border-dashed rounded-xl p-12 text-center cursor-pointer hover:border-primary/80"
        onClick={selectZip}
      >
        <Upload className="h-10 w-10 mx-auto mb-3 text-muted-foreground" />
        <p className="font-medium mb-1">Click to choose a ZIP file</p>
        <p className="text-sm text-muted-foreground">The ZIP can contain multiple folders and DOCX files inside.</p>
      </div>

      {file && (
        <div className="stat-card flex items-center gap-4 mt-6">
          <FileArchive className="h-5 w-5 text-muted-foreground shrink-0" />
          <div className="flex-1 min-w-0">
            <p className="text-sm font-medium truncate">{file.name}</p>
            <p className="text-xs text-muted-foreground">{(file.size / 1024).toFixed(1)} KB</p>
          </div>
          <Button variant="outline" size="sm" onClick={() => setFile(null)} disabled={uploading}>
            Clear
          </Button>
        </div>
      )}

      <div className="mt-6 flex gap-2">
        <Button onClick={handleUpload} disabled={uploading || !file} className="gap-2">
          {uploading ? 'Uploading…' : 'Upload ZIP'}
        </Button>
        <Button type="button" variant="outline" onClick={selectZip} disabled={uploading}>
          Choose ZIP
        </Button>
      </div>
    </div>
  );
}
