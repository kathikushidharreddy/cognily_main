import { useState, useEffect } from 'react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Slider } from '@/components/ui/slider';
import { Switch } from '@/components/ui/switch';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { toast } from 'sonner';
import type { Blueprint } from '@/lib/mockData';
import { apiFetch, apiJson } from '@/lib/apiClient';

export default function BlueprintPage() {
  const [bpName, setBpName] = useState('My Blueprint');
  const [bpSubject, setBpSubject] = useState('General');
  const [totalMarks, setTotalMarks] = useState(100);
  const [sectionAMarks, setSectionAMarks] = useState(2);
  const [sectionACount, setSectionACount] = useState(10);
  const [sectionBMarks, setSectionBMarks] = useState(10);
  const [sectionBCount, setSectionBCount] = useState(8);
  const [orQuestions, setOrQuestions] = useState(true);
  const [savedId, setSavedId] = useState<number | null>(null);

  const [bloomDist, setBloomDist] = useState({
    Remember: 15,
    Understand: 20,
    Apply: 25,
    Analyze: 20,
    Evaluate: 10,
    Create: 10,
  });
  const [diffDist, setDiffDist] = useState({ Easy: 30, Medium: 40, Hard: 30 });

  useEffect(() => {
    const raw = localStorage.getItem('cognitiveqp_blueprint');
    if (raw) {
      try {
        const b = JSON.parse(raw) as Blueprint;
        setTotalMarks(b.total_marks);
        if (b.sections[0]) {
          setSectionAMarks(b.sections[0].marks_per_question);
          setSectionACount(b.sections[0].count);
        }
        if (b.sections[1]) {
          setSectionBMarks(b.sections[1].marks_per_question);
          setSectionBCount(b.sections[1].count);
        }
        setOrQuestions(b.or_questions);
        setBloomDist(b.bloom_distribution as typeof bloomDist);
        setDiffDist(b.difficulty_distribution as typeof diffDist);
      } catch {
        /* ignore */
      }
    }
  }, []);

  useEffect(() => {
    const storedId = localStorage.getItem('cognily_blueprint_id');
    if (!storedId) return;
    const id = parseInt(storedId, 10);
    if (!id) return;
    setSavedId(id);
    (async () => {
      try {
        const bp = await apiFetch<{ id: number; name: string; blueprint_json: Blueprint }>(`/api/blueprints/${id}`);
        setBpName(bp.name);
        const b = bp.blueprint_json;
        setTotalMarks(b.total_marks);
        if (b.sections[0]) {
          setSectionAMarks(b.sections[0].marks_per_question);
          setSectionACount(b.sections[0].count);
        }
        if (b.sections[1]) {
          setSectionBMarks(b.sections[1].marks_per_question);
          setSectionBCount(b.sections[1].count);
        }
        setOrQuestions(b.or_questions);
        setBloomDist(b.bloom_distribution as typeof bloomDist);
        setDiffDist(b.difficulty_distribution as typeof diffDist);
      } catch {
        /* ignore and keep local fallback */
      }
    })();
  }, []);

  const updateBloom = (key: string, val: number) => {
    setBloomDist((prev) => ({ ...prev, [key]: val }));
  };

  const updateDiff = (key: string, val: number) => {
    setDiffDist((prev) => ({ ...prev, [key]: val }));
  };

  const saveBlueprint = async () => {
    const blueprint_json: Blueprint = {
      total_marks: totalMarks,
      sections: [
        { name: 'Section A', marks_per_question: sectionAMarks, count: sectionACount },
        { name: 'Section B', marks_per_question: sectionBMarks, count: sectionBCount },
      ],
      or_questions: orQuestions,
      bloom_distribution: bloomDist,
      difficulty_distribution: diffDist,
    };
    localStorage.setItem('cognitiveqp_blueprint', JSON.stringify(blueprint_json));
    try {
      if (savedId) {
        await apiJson(`/api/blueprints/${savedId}`, 'PATCH', {
          name: bpName,
          subject: bpSubject,
          blueprint_json,
        });
      } else {
        const created = await apiJson<{ id: number }>('/api/blueprints', 'POST', {
          name: bpName,
          subject: bpSubject,
          blueprint_json,
        });
        setSavedId(created.id);
        localStorage.setItem('cognily_blueprint_id', String(created.id));
      }
      toast.success('Blueprint saved');
    } catch (e) {
      toast.error(e instanceof Error ? e.message : 'Blueprint save failed');
    }
  };

  return (
    <div className="page-container animate-fade-in">
      <div>
        <h1 className="page-title">Blueprint Builder</h1>
        <p className="page-subtitle">Configure the structure of your question paper</p>
      </div>

      <div className="max-w-md space-y-2 mb-6">
        <Label>Blueprint name</Label>
        <Input value={bpName} onChange={(e) => setBpName(e.target.value)} />
      </div>

      <div className="max-w-md space-y-2 mb-6">
        <Label>Subject</Label>
        <Input value={bpSubject} onChange={(e) => setBpSubject(e.target.value)} placeholder="e.g., Data Structures, Algorithms" />
      </div>

      <div className="grid md:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle className="text-sm font-medium">Paper Structure</CardTitle>
          </CardHeader>
          <CardContent className="space-y-5">
            <div className="space-y-2">
              <Label>Total Marks</Label>
              <Input type="number" value={totalMarks} onChange={(e) => setTotalMarks(parseInt(e.target.value, 10) || 0)} />
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label>Section A - Marks/Q</Label>
                <Input type="number" value={sectionAMarks} onChange={(e) => setSectionAMarks(parseInt(e.target.value, 10) || 0)} />
              </div>
              <div className="space-y-2">
                <Label>Section A - Count</Label>
                <Input type="number" value={sectionACount} onChange={(e) => setSectionACount(parseInt(e.target.value, 10) || 0)} />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label>Section B - Marks/Q</Label>
                <Input type="number" value={sectionBMarks} onChange={(e) => setSectionBMarks(parseInt(e.target.value, 10) || 0)} />
              </div>
              <div className="space-y-2">
                <Label>Section B - Count</Label>
                <Input type="number" value={sectionBCount} onChange={(e) => setSectionBCount(parseInt(e.target.value, 10) || 0)} />
              </div>
            </div>
            <div className="flex items-center gap-3">
              <Switch checked={orQuestions} onCheckedChange={setOrQuestions} />
              <Label>Include OR questions</Label>
            </div>
            <p className="text-xs text-muted-foreground">
              Calculated: {sectionAMarks * sectionACount + sectionBMarks * sectionBCount} marks
            </p>
          </CardContent>
        </Card>

        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="text-sm font-medium">Bloom&apos;s Distribution (%)</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              {Object.entries(bloomDist).map(([key, val]) => (
                <div key={key} className="space-y-1.5">
                  <div className="flex justify-between text-sm">
                    <span>{key}</span>
                    <span className="text-muted-foreground">{val}%</span>
                  </div>
                  <Slider value={[val]} onValueChange={([v]) => updateBloom(key, v)} max={100} step={5} />
                </div>
              ))}
              <p className="text-xs text-muted-foreground">Total: {Object.values(bloomDist).reduce((a, b) => a + b, 0)}%</p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-sm font-medium">Difficulty Distribution (%)</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              {Object.entries(diffDist).map(([key, val]) => (
                <div key={key} className="space-y-1.5">
                  <div className="flex justify-between text-sm">
                    <span>{key}</span>
                    <span className="text-muted-foreground">{val}%</span>
                  </div>
                  <Slider value={[val]} onValueChange={([v]) => updateDiff(key, v)} max={100} step={5} />
                </div>
              ))}
              <p className="text-xs text-muted-foreground">Total: {Object.values(diffDist).reduce((a, b) => a + b, 0)}%</p>
            </CardContent>
          </Card>
        </div>
      </div>

      <Button onClick={saveBlueprint} size="lg">
        Save Blueprint
      </Button>
    </div>
  );
}
