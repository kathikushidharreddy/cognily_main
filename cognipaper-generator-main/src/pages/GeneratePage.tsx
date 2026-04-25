import { useState, useMemo, useEffect } from 'react';
import type { Blueprint } from '@/lib/mockData';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Loader2, FileText, CheckCircle2 } from 'lucide-react';
import { toast } from 'sonner';
import { apiFetch, apiJson } from '@/lib/apiClient';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Input } from '@/components/ui/input';

type GenQuestion = {
  id?: number;
  question_text: string;
  marks?: number | null;
  unit?: string | null;
  bloom_level?: string | null;
  difficulty?: string | null;
};

type PaperOut = {
  id: number;
  title: string;
  total_marks: number;
  blueprint: Record<string, unknown>;
  selected_questions: GenQuestion[];
};

export default function GeneratePage() {
  const [generating, setGenerating] = useState(false);
  const [paper, setPaper] = useState<PaperOut | null>(null);
  const [topics, setTopics] = useState('');
  const [blueprints, setBlueprints] = useState<Array<{ id: number; name: string; blueprint_json: Blueprint }>>([]);
  const [selectedBlueprintId, setSelectedBlueprintId] = useState<string>(() => localStorage.getItem('cognily_blueprint_id') || '');

  const fallback: Blueprint = {
    total_marks: 100,
    sections: [
      { name: 'Section A', marks_per_question: 2, count: 10 },
      { name: 'Section B', marks_per_question: 10, count: 8 },
    ],
    or_questions: true,
    bloom_distribution: { Remember: 15, Understand: 20, Apply: 25, Analyze: 20, Evaluate: 10, Create: 10 },
    difficulty_distribution: { Easy: 30, Medium: 40, Hard: 30 },
  };
  const blueprint: Blueprint =
    blueprints.find((b) => String(b.id) === selectedBlueprintId)?.blueprint_json ||
    (localStorage.getItem('cognitiveqp_blueprint')
      ? (JSON.parse(localStorage.getItem('cognitiveqp_blueprint') || '{}') as Blueprint)
      : fallback);

  useEffect(() => {
    (async () => {
      try {
        const data = await apiFetch<{ items: Array<{ id: number; name: string; blueprint_json: Blueprint }> }>(
          '/api/blueprints'
        );
        setBlueprints(data.items || []);
        if (!selectedBlueprintId && data.items?.length) {
          const first = String(data.items[0].id);
          setSelectedBlueprintId(first);
          localStorage.setItem('cognily_blueprint_id', first);
        }
      } catch {
        /* ignore */
      }
    })();
  }, []);

  const generate = async () => {
    setGenerating(true);
    try {
      const units = ['1', '2', '3', '4'];
      const sectionTotalCount = blueprint.sections.reduce((acc, s) => acc + s.count, 0);
      const marks_distribution = blueprint.sections.reduce<Record<string, number>>((acc, s) => {
        const key = String(s.marks_per_question);
        acc[key] = (acc[key] || 0) + s.count;
        return acc;
      }, {});
      const difficulty_distribution = {
        easy: Math.max(0, Math.round((blueprint.difficulty_distribution.Easy / 100) * sectionTotalCount)),
        medium: Math.max(0, Math.round((blueprint.difficulty_distribution.Medium / 100) * sectionTotalCount)),
      };
      const hard = Math.max(0, sectionTotalCount - difficulty_distribution.easy - difficulty_distribution.medium);
      const out = await apiJson<PaperOut>('/api/papers/generate', 'POST', {
        title: selectedBlueprintId
          ? `Paper from ${blueprints.find((b) => String(b.id) === selectedBlueprintId)?.name || 'Blueprint'}`
          : 'Question Paper',
        total_marks: blueprint.total_marks,
        units,
        number_of_questions: sectionTotalCount,
        topics: topics
          .split(',')
          .map((t) => t.trim())
          .filter(Boolean),
        marks_distribution,
        difficulty_distribution: {
          easy: difficulty_distribution.easy,
          medium: difficulty_distribution.medium,
          hard,
        },
      });
      setPaper(out);
      toast.success('Paper generated from your question bank');
    } catch (e) {
      toast.error(e instanceof Error ? e.message : 'Generation failed');
    } finally {
      setGenerating(false);
    }
  };

  const totalMarks = useMemo(() => {
    if (!paper?.selected_questions) return 0;
    return paper.selected_questions.reduce((acc, q) => acc + (Number(q.marks) || 0), 0);
  }, [paper]);

  const allQuestions = useMemo(() => {
    return paper?.selected_questions ?? [];
  }, [paper]);

  return (
    <div className="page-container animate-fade-in">
      <div>
        <h1 className="page-title">Generate Paper</h1>
        <p className="page-subtitle">Build a paper from your blueprint and stored questions</p>
      </div>

      <div className="max-w-sm">
        <p className="text-sm text-muted-foreground mb-2">Choose Blueprint</p>
        <Select
          value={selectedBlueprintId || 'local'}
          onValueChange={(v) => {
            if (v === 'local') {
              setSelectedBlueprintId('');
              localStorage.removeItem('cognily_blueprint_id');
              return;
            }
            setSelectedBlueprintId(v);
            localStorage.setItem('cognily_blueprint_id', v);
          }}
        >
          <SelectTrigger>
            <SelectValue placeholder="Select blueprint" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="local">Local Draft</SelectItem>
            {blueprints.map((bp) => (
              <SelectItem key={bp.id} value={String(bp.id)}>
                {bp.name}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>
      <div className="max-w-xl">
        <p className="text-sm text-muted-foreground mb-2">Topics (comma separated)</p>
        <Input
          placeholder="e.g. normalization, parser, optimization, security"
          value={topics}
          onChange={(e) => setTopics(e.target.value)}
        />
      </div>

      {blueprint && (
        <Card>
          <CardHeader>
            <CardTitle className="text-sm font-medium">Blueprint Summary</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
              <div>
                <p className="text-muted-foreground">Total Marks</p>
                <p className="font-medium">{blueprint.total_marks}</p>
              </div>
              {blueprint.sections.map((s) => (
                <div key={s.name}>
                  <p className="text-muted-foreground">{s.name}</p>
                  <p className="font-medium">
                    {s.count} × {s.marks_per_question}m
                  </p>
                </div>
              ))}
              <div>
                <p className="text-muted-foreground">OR Questions</p>
                <p className="font-medium">{blueprint.or_questions ? 'Yes' : 'No'}</p>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      <Button onClick={generate} disabled={generating} size="lg" className="gap-2">
        {generating ? <Loader2 className="h-4 w-4 animate-spin" /> : <FileText className="h-4 w-4" />}
        {generating ? 'Generating…' : 'Generate Paper'}
      </Button>

      {paper && (
        <div className="space-y-6">
          <div className="flex gap-3 flex-wrap items-center">
            <Badge variant="secondary" className="gap-1">
              <CheckCircle2 className="h-3 w-3" /> Saved paper #{paper.id}
            </Badge>
            <Badge variant="outline">Total: {totalMarks} marks</Badge>
            <Badge variant="outline">Questions: {allQuestions.length}</Badge>
          </div>
          <Card>
            <CardHeader>
              <CardTitle className="text-sm font-medium">Generated Questions</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              {allQuestions.map((q, i) => (
                <div key={q.id ?? i} className="flex gap-3 text-sm">
                  <span className="text-muted-foreground shrink-0 w-6">{i + 1}.</span>
                  <div className="flex-1">
                    <p>{q.question_text}</p>
                    <p className="text-xs text-muted-foreground mt-1">
                      [{q.marks ?? '—'}m · {q.bloom_level ?? '—'} · {q.difficulty ?? '—'}]
                    </p>
                  </div>
                </div>
              ))}
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}
