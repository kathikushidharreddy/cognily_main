import { useState, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { Upload, FileText } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { toast } from 'sonner';
import { uploadPapers } from '@/lib/apiClient';

export default function UploadPage() {
  const [files, setFiles] = useState<File[]>([]);
  const [dragOver, setDragOver] = useState(false);
  const [uploading, setUploading] = useState(false);
  const navigate = useNavigate();

  const addFiles = useCallback((fileList: FileList) => {
    const next = Array.from(fileList).filter((f) => {
      const ext = f.name.split('.').pop()?.toLowerCase();
      return ext === 'pdf' || ext === 'docx' || ext === 'txt';
    });
    if (!next.length) {
      toast.error('Please choose PDF, DOCX, or TXT files');
      return;
    }
    setFiles((prev) => [...prev, ...next]);
  }, []);

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragOver(false);
      if (e.dataTransfer.files.length) addFiles(e.dataTransfer.files);
    },
    [addFiles]
  );

  const startUpload = async () => {
    if (!files.length) {
      toast.error('Add at least one file');
      return;
    }
    setUploading(true);
    try {
      const res = await uploadPapers(files);
      toast.success(`Uploaded successfully. Extracted ${res.questions_created} questions`);
      navigate('/question-bank');
    } catch (e) {
      toast.error(e instanceof Error ? e.message : 'Upload failed');
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="page-container animate-fade-in">
      <div>
        <h1 className="page-title">Upload Papers</h1>
        <p className="page-subtitle">Upload PDF or DOCX files for question extraction</p>
      </div>

      <div
        className={`border-2 border-dashed rounded-xl p-12 text-center transition-colors cursor-pointer
          ${dragOver ? 'border-primary bg-primary/5' : 'border-border hover:border-primary/40'}`}
        onDragOver={(e) => {
          e.preventDefault();
          setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={handleDrop}
        onClick={() => {
          const input = document.createElement('input');
          input.type = 'file';
          input.multiple = true;
          input.accept = '.pdf,.docx,.txt';
          input.onchange = (e) => {
            const target = e.target as HTMLInputElement;
            if (target.files?.length) addFiles(target.files);
          };
          input.click();
        }}
      >
        <Upload className="h-10 w-10 mx-auto mb-3 text-muted-foreground" />
        <p className="font-medium mb-1">Drop files here or click to browse</p>
        <p className="text-sm text-muted-foreground">PDF, DOCX, TXT supported</p>
      </div>

      {files.length > 0 && (
        <div className="space-y-3">
          {files.map((f) => (
            <div key={`${f.name}-${f.size}`} className="stat-card flex items-center gap-4">
              <FileText className="h-5 w-5 text-muted-foreground shrink-0" />
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium truncate">{f.name}</p>
              </div>
            </div>
          ))}
          <div className="flex gap-2">
            <Button onClick={startUpload} disabled={uploading} className="gap-2">
              {uploading ? 'Uploading…' : 'Upload & extract'}
            </Button>
            <Button type="button" variant="outline" onClick={() => setFiles([])} disabled={uploading}>
              Clear
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}
