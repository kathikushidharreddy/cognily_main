import { useState, useMemo, useEffect } from 'react';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Eye, Flag, Download, Search, Loader2, Trash2 } from 'lucide-react';
import { toast } from 'sonner';
import { apiFetch, apiJson, downloadAuthorized } from '@/lib/apiClient';

type ApiQuestion = {
  id: number;
  question_text: string;
  marks: number | null;
  unit: string | null;
  bloom_level: string | null;
  difficulty: string | null;
  flagged: boolean;
  source_paper?: string | null;
};

export default function QuestionBankPage() {
  const [items, setItems] = useState<ApiQuestion[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [unitFilter, setUnitFilter] = useState('all');
  const [diffFilter, setDiffFilter] = useState('all');
  const [bloomFilter, setBloomFilter] = useState('all');
  const [marksFilter, setMarksFilter] = useState('all');
  const [viewQ, setViewQ] = useState<ApiQuestion | null>(null);

  const load = async () => {
    setLoading(true);
    try {
      const data = await apiFetch<{ items: ApiQuestion[]; total: number }>('/api/questions?limit=200&page=1');
      setItems(data.items);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : 'Failed to load questions');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const units = useMemo(() => {
    const u = new Set<string>();
    items.forEach((q) => {
      if (q.unit) u.add(q.unit);
    });
    return Array.from(u).sort();
  }, [items]);

  const filtered = useMemo(() => {
    return items.filter((q) => {
      if (search && !q.question_text.toLowerCase().includes(search.toLowerCase())) return false;
      if (unitFilter !== 'all' && q.unit !== unitFilter) return false;
      if (diffFilter !== 'all' && q.difficulty !== diffFilter) return false;
      if (bloomFilter !== 'all' && q.bloom_level !== bloomFilter) return false;
      if (marksFilter !== 'all' && String(q.marks) !== marksFilter) return false;
      return true;
    });
  }, [items, search, unitFilter, diffFilter, bloomFilter, marksFilter]);

  const exportCSV = async () => {
    try {
      const blob = await downloadAuthorized('/api/questions/export.csv');
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'question_bank.csv';
      a.click();
      URL.revokeObjectURL(url);
      toast.success('CSV downloaded');
    } catch (e) {
      toast.error(e instanceof Error ? e.message : 'Export failed');
    }
  };

  const toggleFlag = async (q: ApiQuestion) => {
    try {
      await apiJson(`/api/questions/${q.id}`, 'PATCH', { flagged: !q.flagged });
      setItems((prev) => prev.map((x) => (x.id === q.id ? { ...x, flagged: !x.flagged } : x)));
      toast.success(q.flagged ? 'Unflagged' : 'Flagged');
    } catch (e) {
      toast.error(e instanceof Error ? e.message : 'Update failed');
    }
  };

  const removeQuestion = async (q: ApiQuestion) => {
    try {
      await apiFetch(`/api/questions/${q.id}`, { method: 'DELETE' });
      setItems((prev) => prev.filter((x) => x.id !== q.id));
      toast.success('Question removed');
    } catch (e) {
      toast.error(e instanceof Error ? e.message : 'Delete failed');
    }
  };

  return (
    <div className="page-container animate-fade-in">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="page-title">Question Bank</h1>
          <p className="page-subtitle">
            {loading ? (
              <span className="inline-flex items-center gap-2">
                <Loader2 className="h-4 w-4 animate-spin" /> Loading…
              </span>
            ) : (
              `${filtered.length} questions`
            )}
          </p>
        </div>
        <Button variant="outline" onClick={exportCSV} className="gap-2" disabled={loading}>
          <Download className="h-4 w-4" /> Export CSV
        </Button>
      </div>

      <div className="flex flex-wrap gap-3">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
          <Input
            placeholder="Search questions…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="pl-9"
          />
        </div>
        <Select value={unitFilter} onValueChange={setUnitFilter}>
          <SelectTrigger className="w-32">
            <SelectValue placeholder="Unit" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All Units</SelectItem>
            {units.map((u) => (
              <SelectItem key={u} value={u}>
                {u}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <Select value={diffFilter} onValueChange={setDiffFilter}>
          <SelectTrigger className="w-32">
            <SelectValue placeholder="Difficulty" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All</SelectItem>
            {['Easy', 'Medium', 'Hard'].map((d) => (
              <SelectItem key={d} value={d}>
                {d}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <Select value={bloomFilter} onValueChange={setBloomFilter}>
          <SelectTrigger className="w-36">
            <SelectValue placeholder="Bloom" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All Levels</SelectItem>
            {['Remember', 'Understand', 'Apply', 'Analyze', 'Evaluate', 'Create'].map((b) => (
              <SelectItem key={b} value={b}>
                {b}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <Select value={marksFilter} onValueChange={setMarksFilter}>
          <SelectTrigger className="w-28">
            <SelectValue placeholder="Marks" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All</SelectItem>
            {Array.from(new Set(items.map((q) => q.marks).filter((m) => m != null)))
              .sort((a, b) => Number(a) - Number(b))
              .map((m) => (
                <SelectItem key={String(m)} value={String(m)}>
                  {m} marks
                </SelectItem>
              ))}
          </SelectContent>
        </Select>
      </div>

      <div className="border rounded-xl overflow-auto">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead className="min-w-[300px]">Question</TableHead>
              <TableHead>Marks</TableHead>
              <TableHead>Unit</TableHead>
              <TableHead>Bloom</TableHead>
              <TableHead>Difficulty</TableHead>
              <TableHead className="text-right">Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {filtered.map((q) => (
              <TableRow key={q.id}>
                <TableCell className="text-sm max-w-md truncate">{q.question_text}</TableCell>
                <TableCell>{q.marks ?? '—'}</TableCell>
                <TableCell>{q.unit ?? '—'}</TableCell>
                <TableCell>
                  <Badge variant="secondary">{q.bloom_level ?? '—'}</Badge>
                </TableCell>
                <TableCell>
                  <Badge
                    variant={q.difficulty === 'Hard' ? 'destructive' : q.difficulty === 'Easy' ? 'secondary' : 'outline'}
                  >
                    {q.difficulty ?? '—'}
                  </Badge>
                </TableCell>
                <TableCell className="text-right">
                  <div className="flex gap-1 justify-end">
                    <Button variant="ghost" size="icon" className="h-8 w-8" onClick={() => setViewQ(q)}>
                      <Eye className="h-3.5 w-3.5" />
                    </Button>
                    <Button variant="ghost" size="icon" className="h-8 w-8" onClick={() => toggleFlag(q)}>
                      <Flag className={q.flagged ? 'h-3.5 w-3.5 text-destructive' : 'h-3.5 w-3.5'} />
                    </Button>
                    <Button variant="ghost" size="icon" className="h-8 w-8" onClick={() => removeQuestion(q)}>
                      <Trash2 className="h-3.5 w-3.5" />
                    </Button>
                  </div>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>

      <Dialog open={!!viewQ} onOpenChange={() => setViewQ(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Question Details</DialogTitle>
          </DialogHeader>
          {viewQ && (
            <div className="space-y-3 text-sm">
              <p>{viewQ.question_text}</p>
              <div className="flex flex-wrap gap-2">
                <Badge>{viewQ.marks ?? '—'} marks</Badge>
                <Badge variant="secondary">{viewQ.unit ?? '—'}</Badge>
                <Badge variant="secondary">{viewQ.bloom_level ?? '—'}</Badge>
                <Badge variant={viewQ.difficulty === 'Hard' ? 'destructive' : 'outline'}>{viewQ.difficulty ?? '—'}</Badge>
              </div>
              {viewQ.source_paper && <p className="text-muted-foreground">Source: {viewQ.source_paper}</p>}
            </div>
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
}
