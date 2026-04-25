import { useState, useEffect, useCallback } from 'react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Switch } from '@/components/ui/switch';
import { Badge } from '@/components/ui/badge';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Progress } from '@/components/ui/progress';
import { toast } from 'sonner';
import { apiFetch, apiJson } from '@/lib/apiClient';
import { Link } from 'react-router-dom';

type PreviewRow = {
  question_text: string;
  marks: number | null;
  unit: string | null;
  part: string | null;
  bloom_level: string | null;
  difficulty: string | null;
  subject: string | null;
  qtype: string | null;
  included: boolean;
};

function mapPreview(raw: Record<string, unknown>): PreviewRow {
  return {
    question_text: String(raw.question_text ?? ''),
    marks: raw.marks != null ? Number(raw.marks) : null,
    unit: raw.unit != null ? String(raw.unit) : null,
    part: raw.part != null ? String(raw.part) : null,
    bloom_level: raw.bloom_level != null ? String(raw.bloom_level) : null,
    difficulty: raw.difficulty != null ? String(raw.difficulty) : null,
    subject: raw.subject != null ? String(raw.subject) : null,
    qtype: raw.qtype != null ? String(raw.qtype) : null,
    included: true,
  };
}

export default function ExtractionPage() {
  const [jobId, setJobId] = useState<string | null>(() => sessionStorage.getItem('cognily_pending_job'));
  const [jobStatus, setJobStatus] = useState<string>('');
  const [progress, setProgress] = useState(0);
  const [message, setMessage] = useState('');
  const [rows, setRows] = useState<PreviewRow[]>([]);
  const [committing, setCommitting] = useState(false);

  useEffect(() => {
    if (!jobId) return;
    let cancelled = false;
    const tick = async () => {
      try {
        const j = (await apiFetch<Record<string, unknown>>(`/api/jobs/${jobId}`)) as {
          status?: string;
          progress?: number;
          message?: string;
          extracted_preview?: Record<string, unknown>[];
        };
        if (cancelled) return;
        setJobStatus(j.status || '');
        setProgress(typeof j.progress === 'number' ? j.progress : 0);
        setMessage(j.message || '');
        if (j.status === 'done' && Array.isArray(j.extracted_preview)) {
          setRows(j.extracted_preview.map(mapPreview));
        }
      } catch {
        if (!cancelled) toast.error('Could not load job status');
      }
    };
    tick();
    const id = window.setInterval(tick, 1200);
    return () => {
      cancelled = true;
      window.clearInterval(id);
    };
  }, [jobId]);

  const toggleInclude = (index: number) => {
    setRows((prev) => prev.map((r, i) => (i === index ? { ...r, included: !r.included } : r)));
  };

  const updateField = (index: number, field: keyof PreviewRow, value: string | number | null) => {
    setRows((prev) => prev.map((r, i) => (i === index ? { ...r, [field]: value } : r)));
  };

  const commitToDatabase = useCallback(async () => {
    if (!jobId) {
      toast.error('No extraction job');
      return;
    }
    const questions = rows
      .filter((r) => r.included)
      .map((r) => ({
        question_text: r.question_text,
        marks: r.marks,
        unit: r.unit,
        part: r.part,
        bloom_level: r.bloom_level,
        difficulty: r.difficulty,
        subject: r.subject,
        qtype: r.qtype,
      }));
    if (!questions.length) {
      toast.error('Select at least one question to commit');
      return;
    }
    setCommitting(true);
    try {
      const res = (await apiJson<{ committed: number }>('/api/ingest/commit', 'POST', {
        job_id: jobId,
        questions,
      })) as { committed: number };
      toast.success(`${res.committed} questions saved to the question bank`);
      sessionStorage.removeItem('cognily_pending_job');
      setJobId(null);
      setRows([]);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : 'Commit failed');
    } finally {
      setCommitting(false);
    }
  }, [jobId, rows]);

  const bloomVariant = (level: string) => {
    const map: Record<string, 'default' | 'secondary' | 'destructive' | 'outline'> = {
      Remember: 'secondary',
      Understand: 'secondary',
      Apply: 'default',
      Analyze: 'default',
      Evaluate: 'destructive',
      Create: 'destructive',
    };
    return map[level] || 'outline';
  };

  if (!jobId) {
    return (
      <div className="page-container animate-fade-in">
        <h1 className="page-title">Extraction Review</h1>
        <p className="text-muted-foreground mb-4">No active extraction job. Upload papers first.</p>
        <Button asChild>
          <Link to="/upload">Go to Upload</Link>
        </Button>
      </div>
    );
  }

  return (
    <div className="page-container animate-fade-in">
      <div className="flex flex-col gap-2 md:flex-row md:items-center md:justify-between">
        <div>
          <h1 className="page-title">Extraction Review</h1>
          <p className="page-subtitle">Review extracted questions, then commit to your bank</p>
        </div>
        <Button onClick={commitToDatabase} disabled={committing || jobStatus !== 'done'}>
          {committing ? 'Saving…' : 'Commit to database'}
        </Button>
      </div>

      {jobStatus !== 'done' && (
        <div className="space-y-2 max-w-md">
          <p className="text-sm text-muted-foreground">{message || 'Processing…'}</p>
          <Progress value={progress} />
        </div>
      )}

      {rows.length === 0 && jobStatus === 'done' && (
        <p className="text-muted-foreground">No questions were parsed from these files. Try clearer numbered questions in the PDF.</p>
      )}

      {rows.length > 0 && (
        <div className="border rounded-xl overflow-auto">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead className="w-12">Include</TableHead>
                <TableHead className="min-w-[300px]">Question</TableHead>
                <TableHead>Marks</TableHead>
                <TableHead>Unit</TableHead>
                <TableHead>Bloom Level</TableHead>
                <TableHead>Difficulty</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {rows.map((q, idx) => (
                <TableRow key={idx} className={!q.included ? 'opacity-50' : ''}>
                  <TableCell>
                    <Switch checked={q.included} onCheckedChange={() => toggleInclude(idx)} />
                  </TableCell>
                  <TableCell>
                    <Input
                      value={q.question_text}
                      onChange={(e) => updateField(idx, 'question_text', e.target.value)}
                      className="border-0 p-0 h-auto text-sm bg-transparent shadow-none focus-visible:ring-0"
                    />
                  </TableCell>
                  <TableCell>
                    <Input
                      type="number"
                      value={q.marks ?? ''}
                      onChange={(e) => updateField(idx, 'marks', e.target.value === '' ? null : parseFloat(e.target.value))}
                      className="w-16 h-8 text-center"
                    />
                  </TableCell>
                  <TableCell>
                    <Input
                      value={q.unit ?? ''}
                      onChange={(e) => updateField(idx, 'unit', e.target.value || null)}
                      className="w-20 h-8"
                    />
                  </TableCell>
                  <TableCell>
                    <Badge variant={bloomVariant(q.bloom_level || '')}>{q.bloom_level || '—'}</Badge>
                  </TableCell>
                  <TableCell>
                    <Badge
                      variant={q.difficulty === 'Hard' ? 'destructive' : q.difficulty === 'Easy' ? 'secondary' : 'outline'}
                    >
                      {q.difficulty || '—'}
                    </Badge>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}
    </div>
  );
}
