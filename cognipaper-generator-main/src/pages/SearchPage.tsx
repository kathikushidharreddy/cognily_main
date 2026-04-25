import { useState, useEffect } from 'react';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Card, CardContent } from '@/components/ui/card';
import { Search as SearchIcon, Plus, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import { apiJson } from '@/lib/apiClient';

type SearchHit = {
  id: number;
  question_text: string;
  marks: number | null;
  unit: string | null;
  bloom_level: string | null;
  difficulty: string | null;
  flagged: boolean;
};

export default function SearchPage() {
  const [query, setQuery] = useState('');
  const [unitFilter, setUnitFilter] = useState('all');
  const [diffFilter, setDiffFilter] = useState('all');
  const [marksFilter, setMarksFilter] = useState('all');
  const [results, setResults] = useState<SearchHit[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    const t = window.setTimeout(async () => {
      if (!query.trim() && unitFilter === 'all' && diffFilter === 'all' && marksFilter === 'all') {
        setResults([]);
        return;
      }
      setLoading(true);
      try {
        const body: Record<string, unknown> = {
          query: query.trim(),
          limit: 50,
        };
        if (unitFilter !== 'all') body.unit = unitFilter;
        if (diffFilter !== 'all') body.difficulty = diffFilter.toLowerCase();
        if (marksFilter !== 'all') body.marks = parseFloat(marksFilter);
        const data = await apiJson<{ results: SearchHit[] }>('/api/search/questions', 'POST', body);
        setResults(data.results || []);
      } catch (e) {
        toast.error(e instanceof Error ? e.message : 'Search failed');
        setResults([]);
      } finally {
        setLoading(false);
      }
    }, 350);
    return () => window.clearTimeout(t);
  }, [query, unitFilter, diffFilter, marksFilter]);

  return (
    <div className="page-container animate-fade-in">
      <div>
        <h1 className="page-title">Search Questions</h1>
        <p className="page-subtitle">Find questions by keyword and filters (server-side)</p>
      </div>

      <div className="flex flex-wrap gap-3">
        <div className="relative flex-1 min-w-[250px]">
          <SearchIcon className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
          <Input
            placeholder="Search by keyword…"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            className="pl-9"
          />
        </div>
        <Select value={unitFilter} onValueChange={setUnitFilter}>
          <SelectTrigger className="w-32">
            <SelectValue placeholder="Unit" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All Units</SelectItem>
            {['Unit 1', 'Unit 2', 'Unit 3', 'Unit 4'].map((u) => (
              <SelectItem key={u} value={u}>
                {u}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <Select value={diffFilter} onValueChange={setDiffFilter}>
          <SelectTrigger className="w-32">
            <SelectValue />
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
        <Select value={marksFilter} onValueChange={setMarksFilter}>
          <SelectTrigger className="w-28">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All</SelectItem>
            {[2, 5, 10].map((m) => (
              <SelectItem key={m} value={String(m)}>
                {m} marks
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {loading && (
        <p className="text-sm text-muted-foreground inline-flex items-center gap-2">
          <Loader2 className="h-4 w-4 animate-spin" /> Searching…
        </p>
      )}

      {!loading && results.length > 0 ? (
        <div className="grid gap-3">
          {results.map((q) => (
            <Card key={q.id}>
              <CardContent className="p-4 flex items-start justify-between gap-4">
                <div className="flex-1 min-w-0">
                  <p className="text-sm mb-2">{q.question_text}</p>
                  <div className="flex flex-wrap gap-1.5">
                    <Badge variant="secondary">{q.marks ?? '—'} marks</Badge>
                    <Badge variant="outline">{q.unit ?? '—'}</Badge>
                    <Badge variant="outline">{q.bloom_level ?? '—'}</Badge>
                    <Badge variant={q.difficulty === 'Hard' ? 'destructive' : 'outline'}>{q.difficulty ?? '—'}</Badge>
                  </div>
                </div>
                <Button size="sm" variant="outline" className="shrink-0 gap-1" onClick={() => toast.success('Use this question in Generate Paper')}>
                  <Plus className="h-3.5 w-3.5" /> Add
                </Button>
              </CardContent>
            </Card>
          ))}
        </div>
      ) : (
        !loading && (
          <div className="text-center py-16 text-muted-foreground">
            <SearchIcon className="h-10 w-10 mx-auto mb-3 opacity-30" />
            <p>Enter a keyword or adjust filters to search</p>
          </div>
        )
      )}
    </div>
  );
}
