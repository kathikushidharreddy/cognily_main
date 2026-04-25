import { useEffect, useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { toast } from 'sonner';
import { apiFetch } from '@/lib/apiClient';
import { FileText, Download } from 'lucide-react';

type PaperItem = {
  id: number;
  title: string;
  total_marks: number;
  created_at?: string | null;
  question_count: number;
};

type PaperDetail = {
  id: number;
  title: string;
  total_marks: number;
  blueprint?: {
    subject?: string;
    achieved_bloom_pct?: Record<string, number>;
    achieved_diff_pct?: Record<string, number>;
    missing_slots?: number;
    sections?: Array<{
      name: string;
      questions: number;
      marks_each: number;
    }>;
  };
  selected_questions: Array<{
    id?: number;
    question_text: string;
    marks?: number;
    bloom_level?: string;
    difficulty?: string;
    section?: string;
    score?: number;
    source?: string;
  }>;
};

export default function SavedPapersPage() {
  const [items, setItems] = useState<PaperItem[]>([]);
  const [selected, setSelected] = useState<PaperDetail | null>(null);

  useEffect(() => {
    (async () => {
      try {
        const data = await apiFetch<{ items: PaperItem[] }>('/api/papers');
        setItems(data.items || []);
      } catch (e) {
        toast.error(e instanceof Error ? e.message : 'Failed to load papers');
      }
    })();
  }, []);

  const openPaper = async (id: number) => {
    try {
      const p = await apiFetch<PaperDetail>(`/api/papers/${id}`);
      setSelected(p);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : 'Failed to load paper');
    }
  };

  const exportPaper = async (id: number, format: 'docx' | 'pdf') => {
    try {
      const response = await fetch(`/api/papers/${id}/export/${format}`);
      if (!response.ok) {
        throw new Error(`Export failed: ${response.statusText}`);
      }

      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `paper_${id}.${format}`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);

      toast.success(`Paper exported as ${format.toUpperCase()}`);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : 'Export failed');
    }
  };

  return (
    <div className="page-container animate-fade-in">
      <div>
        <h1 className="page-title">Saved Papers</h1>
        <p className="page-subtitle">View question papers generated earlier</p>
      </div>

      <div className="grid gap-4">
        {items.map((p) => (
          <Card key={p.id}>
            <CardHeader>
              <CardTitle className="text-base">{p.title}</CardTitle>
            </CardHeader>
            <CardContent className="flex items-center justify-between gap-4">
              <div className="flex flex-wrap gap-2">
                <Badge variant="outline">{p.total_marks} marks</Badge>
                <Badge variant="outline">{p.question_count} questions</Badge>
                {p.created_at && <Badge variant="secondary">{new Date(p.created_at).toLocaleString()}</Badge>}
              </div>
              <div className="flex gap-2">
                <Button
                  onClick={() => exportPaper(p.id, 'docx')}
                  size="sm"
                  variant="outline"
                  className="gap-1"
                >
                  <FileText className="h-3 w-3" />
                  DOCX
                </Button>
                <Button
                  onClick={() => exportPaper(p.id, 'pdf')}
                  size="sm"
                  variant="outline"
                  className="gap-1"
                >
                  <Download className="h-3 w-3" />
                  PDF
                </Button>
                <Button onClick={() => openPaper(p.id)} size="sm">
                  Open
                </Button>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {selected && (
        <div className="space-y-6">
          {/* Paper Header */}
          <Card>
            <CardHeader>
              <CardTitle className="text-xl text-center">{selected.title}</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-center">
                <div className="p-4 bg-blue-50 rounded-lg">
                  <div className="text-2xl font-bold text-blue-600">{selected.total_marks}</div>
                  <div className="text-sm text-blue-600">Total Marks</div>
                </div>
                <div className="p-4 bg-green-50 rounded-lg">
                  <div className="text-2xl font-bold text-green-600">{selected.selected_questions.length}</div>
                  <div className="text-sm text-green-600">Questions</div>
                </div>
                <div className="p-4 bg-purple-50 rounded-lg">
                  <div className="text-2xl font-bold text-purple-600">
                    {selected.blueprint?.subject || 'N/A'}
                  </div>
                  <div className="text-sm text-purple-600">Subject</div>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Educational Quality Metrics */}
          {selected.blueprint && (
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  🎓 Educational Quality Metrics
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  {/* Bloom's Distribution */}
                  <div>
                    <h4 className="font-semibold mb-3 text-blue-700">🧠 Bloom's Taxonomy</h4>
                    <div className="space-y-2">
                      {Object.entries(selected.blueprint.achieved_bloom_pct || {}).map(([level, pct]) => {
                        const descriptions = {
                          L1: 'Remember', L2: 'Understand', L3: 'Apply',
                          L4: 'Analyze', L5: 'Evaluate', L6: 'Create'
                        };
                        return (
                          <div key={level} className="flex justify-between items-center">
                            <span className="text-sm">{level} ({descriptions[level as keyof typeof descriptions]})</span>
                            <span className="font-mono text-sm">{pct.toFixed(1)}%</span>
                          </div>
                        );
                      })}
                    </div>
                  </div>

                  {/* Difficulty Distribution */}
                  <div>
                    <h4 className="font-semibold mb-3 text-green-700">📈 Difficulty Level</h4>
                    <div className="space-y-2">
                      {Object.entries(selected.blueprint.achieved_diff_pct || {}).map(([level, pct]) => (
                        <div key={level} className="flex justify-between items-center">
                          <span className="text-sm">{level}</span>
                          <span className="font-mono text-sm">{pct.toFixed(1)}%</span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>

                {selected.blueprint.missing_slots > 0 && (
                  <div className="mt-4 p-3 bg-yellow-50 border border-yellow-200 rounded">
                    <p className="text-yellow-800 text-sm">
                      ⚠️ {selected.blueprint.missing_slots} slots were filled using AI assistance
                    </p>
                  </div>
                )}
              </CardContent>
            </Card>
          )}

          {/* Instructions */}
          <Card>
            <CardHeader>
              <CardTitle>📋 Instructions</CardTitle>
            </CardHeader>
            <CardContent>
              <ul className="list-disc list-inside space-y-1 text-sm">
                <li>Attempt all questions</li>
                <li>Marks are indicated against each question</li>
                <li>Write your answers clearly and concisely</li>
              </ul>
            </CardContent>
          </Card>

          {/* Questions by Section */}
          {(() => {
            const sections = selected.selected_questions.reduce((acc, q) => {
              const section = q.section || 'General';
              if (!acc[section]) acc[section] = [];
              acc[section].push(q);
              return acc;
            }, {} as Record<string, typeof selected.selected_questions>);

            return Object.entries(sections).map(([sectionName, questions]) => (
              <Card key={sectionName}>
                <CardHeader>
                  <CardTitle className="flex items-center justify-between">
                    <span>📚 Section {sectionName}</span>
                    <Badge variant="outline">
                      {questions.length} questions
                    </Badge>
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  {questions.map((q, i) => {
                    const globalIndex = selected.selected_questions.findIndex(sq => sq.id === q.id) + 1;
                    const bloomDescriptions = {
                      L1: 'Remember', L2: 'Understand', L3: 'Apply',
                      L4: 'Analyze', L5: 'Evaluate', L6: 'Create'
                    };

                    return (
                      <div key={q.id ?? i} className="border-l-4 border-blue-200 pl-4 py-2">
                        <div className="flex items-start justify-between mb-2">
                          <p className="font-medium">
                            Q{globalIndex}. {q.question_text}
                          </p>
                          <div className="flex gap-2 ml-4">
                            {q.bloom_level && (
                              <Badge variant="secondary" className="text-xs">
                                {q.bloom_level} ({bloomDescriptions[q.bloom_level as keyof typeof bloomDescriptions]})
                              </Badge>
                            )}
                            {q.difficulty && (
                              <Badge variant="outline" className="text-xs">
                                {q.difficulty}
                              </Badge>
                            )}
                            {q.marks && (
                              <Badge className="text-xs">
                                {q.marks} marks
                              </Badge>
                            )}
                          </div>
                        </div>
                        {q.score && (
                          <p className="text-xs text-muted-foreground">
                            Selection score: {q.score.toFixed(3)}
                            {q.source && ` • Source: ${q.source}`}
                          </p>
                        )}
                      </div>
                    );
                  })}
                </CardContent>
              </Card>
            ));
          })()}

          {/* Export Actions */}
          <Card>
            <CardHeader>
              <CardTitle>📄 Export Options</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="flex gap-3">
                <Button
                  onClick={() => exportPaper(selected.id, 'docx')}
                  size="sm"
                  variant="outline"
                  className="gap-2"
                >
                  <FileText className="h-4 w-4" />
                  Download DOCX
                </Button>
                <Button
                  onClick={() => exportPaper(selected.id, 'pdf')}
                  size="sm"
                  variant="outline"
                  className="gap-2"
                >
                  <Download className="h-4 w-4" />
                  Download PDF
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}
