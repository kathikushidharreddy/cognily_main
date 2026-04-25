import { useState } from 'react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Badge } from '@/components/ui/badge';
import { Slider } from '@/components/ui/slider';
import { Switch } from '@/components/ui/switch';
import { Loader2, FileText, Plus, Trash2 } from 'lucide-react';
import { toast } from 'sonner';
import { apiJson } from '@/lib/apiClient';

type SectionInput = {
  name: string;
  questions: number;
  marks_each: number;
  bloom?: Record<string, number>;
  difficulty?: Record<string, number>;
};

type BlueprintRequest = {
  title: string;
  subject: string;
  total_marks: number;
  total_questions: number;
  bloom: Record<string, number>;
  difficulty: Record<string, number>;
  sections: SectionInput[];
  subject_code?: string;
  department?: string;
  exam_type?: string;
  co_filter?: string;
  year_filter?: string;
  topics?: string[];
  or_questions?: boolean;
};

type GeneratedPaper = {
  id: number;
  title: string;
  total_marks: number;
  blueprint: Record<string, unknown>;
  selected_questions: Array<{
    question_id: number;
    question_text: string;
    bloom: string;
    difficulty: string;
    marks: number;
    section: string;
    score: number;
    source: string;
  }>;
};

export default function BlueprintGeneratePage() {
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<GeneratedPaper | null>(null);

  const [form, setForm] = useState<BlueprintRequest>({
    title: 'ML Generated Paper',
    subject: 'Data Structures',
    total_marks: 100,
    total_questions: 15,
    bloom: {
      L1: 20,
      L2: 30,
      L3: 25,
      L4: 15,
      L5: 10,
    },
    difficulty: {
      Easy: 40,
      Medium: 35,
      Hard: 25,
    },
    sections: [
      {
        name: 'Part A',
        questions: 10,
        marks_each: 2,
      },
      {
        name: 'Part B',
        questions: 4,
        marks_each: 16,
      },
      {
        name: 'Part C',
        questions: 1,
        marks_each: 12,
        bloom: { L5: 60, L6: 40 },
        difficulty: { Hard: 100 },
      },
    ],
    topics: [],
    or_questions: true,
  });

  const updateBloom = (key: string, value: number) => {
    const newBloom = { ...form.bloom, [key]: value };
    setForm({ ...form, bloom: newBloom });
  };

  const updateDifficulty = (key: string, value: number) => {
    const newDiff = { ...form.difficulty, [key]: value };
    setForm({ ...form, difficulty: newDiff });
  };

  const addSection = () => {
    setForm({
      ...form,
      sections: [
        ...form.sections,
        {
          name: `Part ${String.fromCharCode(65 + form.sections.length)}`,
          questions: 5,
          marks_each: 10,
        },
      ],
    });
  };

  const updateSection = (index: number, updates: Partial<SectionInput>) => {
    const newSections = [...form.sections];
    newSections[index] = { ...newSections[index], ...updates };
    setForm({ ...form, sections: newSections });
  };

  const removeSection = (index: number) => {
    setForm({
      ...form,
      sections: form.sections.filter((_, i) => i !== index),
    });
  };

  const generate = async () => {
    setLoading(true);
    try {
      // Validate percentages
      const bloomTotal = Object.values(form.bloom).reduce((a, b) => a + b, 0);
      const diffTotal = Object.values(form.difficulty).reduce((a, b) => a + b, 0);

      if (Math.abs(bloomTotal - 100) > 1) {
        throw new Error(`Bloom percentages must sum to 100%, got ${bloomTotal}%`);
      }
      if (Math.abs(diffTotal - 100) > 1) {
        throw new Error(`Difficulty percentages must sum to 100%, got ${diffTotal}%`);
      }

      const totalQ = form.sections.reduce((sum, s) => sum + s.questions, 0);
      if (totalQ !== form.total_questions) {
        throw new Error(`Section questions (${totalQ}) must equal total_questions (${form.total_questions})`);
      }

      const payload = {
        ...form,
        topics: form.topics?.filter(t => t.trim()),
        or_questions: form.or_questions,
      };

      const response = await apiJson<GeneratedPaper>('/api/papers/generate-blueprint', 'POST', payload);
      setResult(response);
      toast.success('Paper generated successfully with ML optimization!');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Generation failed');
    } finally {
      setLoading(false);
    }
  };

  const bloomKeys = ['L1', 'L2', 'L3', 'L4', 'L5', 'L6'];
  const diffKeys = ['Easy', 'Medium', 'Hard'];

  return (
    <div className="page-container animate-fade-in">
      <div>
        <h1 className="page-title">ML-Driven Paper Generation</h1>
        <p className="page-subtitle">
          Generate optimized question papers using Bloom taxonomy, difficulty levels, and topic filtering
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Form Section */}
        <div className="space-y-6">
          {/* Basic Info */}
          <Card>
            <CardHeader>
              <CardTitle>Paper Details</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <Label htmlFor="title">Title</Label>
                <Input
                  id="title"
                  value={form.title}
                  onChange={(e) => setForm({ ...form, title: e.target.value })}
                />
              </div>
              <div>
                <Label htmlFor="subject">Subject</Label>
                <Input
                  id="subject"
                  value={form.subject}
                  onChange={(e) => setForm({ ...form, subject: e.target.value })}
                />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <Label htmlFor="total_marks">Total Marks</Label>
                  <Input
                    id="total_marks"
                    type="number"
                    value={form.total_marks}
                    onChange={(e) => setForm({ ...form, total_marks: Number(e.target.value) })}
                  />
                </div>
                <div>
                  <Label htmlFor="total_questions">Total Questions</Label>
                  <Input
                    id="total_questions"
                    type="number"
                    value={form.total_questions}
                    onChange={(e) => setForm({ ...form, total_questions: Number(e.target.value) })}
                  />
                </div>
              </div>
              <div>
                <Label htmlFor="topics">Topics (comma separated)</Label>
                <Input
                  id="topics"
                  placeholder="e.g. algorithms, data structures, sorting"
                  value={form.topics?.join(', ') || ''}
                  onChange={(e) => setForm({
                    ...form,
                    topics: e.target.value.split(',').map(t => t.trim()).filter(Boolean)
                  })}
                />
              </div>
              <div className="flex items-center space-x-2">
                <Switch
                  id="or_questions"
                  checked={form.or_questions || false}
                  onCheckedChange={(checked) => setForm({ ...form, or_questions: checked })}
                />
                <Label htmlFor="or_questions">Include OR questions</Label>
              </div>
            </CardContent>
          </Card>

          {/* Bloom Distribution */}
          <Card>
            <CardHeader>
              <CardTitle>Bloom Taxonomy Distribution (%)</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {bloomKeys.map((key) => (
                  <div key={key} className="space-y-2">
                    <div className="flex justify-between items-center">
                      <Label htmlFor={`bloom-${key}`}>{key}</Label>
                      <span className="text-sm text-muted-foreground">{form.bloom[key] || 0}%</span>
                    </div>
                    <Slider
                      id={`bloom-${key}`}
                      min={0}
                      max={100}
                      step={5}
                      value={[form.bloom[key] || 0]}
                      onValueChange={(value) => updateBloom(key, value[0])}
                      className="w-full"
                    />
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>

          {/* Difficulty Distribution */}
          <Card>
            <CardHeader>
              <CardTitle>Difficulty Distribution (%)</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {diffKeys.map((key) => (
                  <div key={key} className="space-y-2">
                    <div className="flex justify-between items-center">
                      <Label htmlFor={`diff-${key}`}>{key}</Label>
                      <span className="text-sm text-muted-foreground">{form.difficulty[key] || 0}%</span>
                    </div>
                    <Slider
                      id={`diff-${key}`}
                      min={0}
                      max={100}
                      step={5}
                      value={[form.difficulty[key] || 0]}
                      onValueChange={(value) => updateDifficulty(key, value[0])}
                      className="w-full"
                    />
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>

          {/* Sections */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center justify-between">
                Sections
                <Button onClick={addSection} size="sm" variant="outline">
                  <Plus className="h-4 w-4" />
                </Button>
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              {form.sections.map((section, index) => (
                <div key={index} className="border rounded-lg p-4 space-y-3">
                  <div className="flex items-center justify-between">
                    <Input
                      placeholder="Section name"
                      value={section.name}
                      onChange={(e) => updateSection(index, { name: e.target.value })}
                      className="font-medium"
                    />
                    <Button
                      onClick={() => removeSection(index)}
                      size="sm"
                      variant="destructive"
                      disabled={form.sections.length <= 1}
                    >
                      <Trash2 className="h-4 w-4" />
                    </Button>
                  </div>
                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <Label>Questions</Label>
                      <Input
                        type="number"
                        min="1"
                        value={section.questions}
                        onChange={(e) => updateSection(index, { questions: Number(e.target.value) })}
                      />
                    </div>
                    <div>
                      <Label>Marks Each</Label>
                      <Input
                        type="number"
                        min="1"
                        value={section.marks_each}
                        onChange={(e) => updateSection(index, { marks_each: Number(e.target.value) })}
                      />
                    </div>
                  </div>
                </div>
              ))}
            </CardContent>
          </Card>

          <Button onClick={generate} disabled={loading} size="lg" className="w-full gap-2">
            {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <FileText className="h-4 w-4" />}
            {loading ? 'Generating with ML...' : 'Generate Optimized Paper'}
          </Button>
        </div>

        {/* Results Section */}
        <div className="space-y-6">
          {result && (
            <>
              <Card>
                <CardHeader>
                  <CardTitle>Generation Results</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="grid grid-cols-2 gap-4 text-sm">
                    <div>
                      <p className="text-muted-foreground">Paper ID</p>
                      <p className="font-medium">{result.id}</p>
                    </div>
                    <div>
                      <p className="text-muted-foreground">Total Questions</p>
                      <p className="font-medium">{result.selected_questions.length}</p>
                    </div>
                    <div>
                      <p className="text-muted-foreground">Total Marks</p>
                      <p className="font-medium">{result.total_marks}</p>
                    </div>
                    <div>
                      <p className="text-muted-foreground">Source</p>
                      <p className="font-medium">
                        {result.selected_questions.some(q => q.source === 'gemini') ? 'DB + Gemini' : 'Database'}
                      </p>
                    </div>
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle>Questions by Section</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    {Object.entries(
                      result.selected_questions.reduce((acc, q) => {
                        acc[q.section] = acc[q.section] || [];
                        acc[q.section].push(q);
                        return acc;
                      }, {} as Record<string, typeof result.selected_questions>)
                    ).map(([section, questions]) => (
                      <div key={section}>
                        <h4 className="font-medium mb-2">{section} ({questions.length} questions)</h4>
                        <div className="space-y-2">
                          {questions.map((q, i) => (
                            <div key={q.question_id} className="text-sm border-l-2 border-muted pl-3">
                              <div className="flex items-center gap-2 mb-1">
                                <Badge variant="outline" className="text-xs">
                                  {q.bloom}
                                </Badge>
                                <Badge variant="outline" className="text-xs">
                                  {q.difficulty}
                                </Badge>
                                <span className="text-muted-foreground">{q.marks}M</span>
                                {q.source === 'gemini' && (
                                  <Badge variant="secondary" className="text-xs">AI</Badge>
                                )}
                              </div>
                              <p className="text-sm">{q.question_text}</p>
                            </div>
                          ))}
                        </div>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
            </>
          )}
        </div>
      </div>
    </div>
  );
}