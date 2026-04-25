import { useEffect, useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { toast } from 'sonner';
import { apiFetch } from '@/lib/apiClient';
import { useNavigate } from 'react-router-dom';

type BlueprintItem = {
  id: number;
  name: string;
  subject?: string | null;
  blueprint_json: {
    total_marks?: number;
    sections?: Array<{ count: number; marks_per_question: number }>;
  };
};

export default function SavedBlueprintsPage() {
  const [items, setItems] = useState<BlueprintItem[]>([]);
  const navigate = useNavigate();

  useEffect(() => {
    (async () => {
      try {
        const data = await apiFetch<{ items: BlueprintItem[] }>('/api/blueprints');
        setItems(data.items || []);
      } catch (e) {
        toast.error(e instanceof Error ? e.message : 'Failed to load blueprints');
      }
    })();
  }, []);

  return (
    <div className="page-container animate-fade-in">
      <div>
        <h1 className="page-title">Saved Blueprints</h1>
        <p className="page-subtitle">Reuse and generate from previously saved blueprint templates</p>
      </div>
      <div className="grid gap-4">
        {items.map((bp) => {
          const qCount = (bp.blueprint_json.sections || []).reduce((acc, s) => acc + (s.count || 0), 0);
          return (
            <Card key={bp.id}>
              <CardHeader>
                <CardTitle className="text-base">{bp.name}</CardTitle>
              </CardHeader>
              <CardContent className="flex items-center justify-between gap-4">
                <p className="text-sm text-muted-foreground">
                  Total marks: {bp.blueprint_json.total_marks ?? '—'} | Questions: {qCount}
                </p>
                <div className="flex gap-2">
                  <Button
                    variant="outline"
                    onClick={() => {
                      localStorage.setItem('cognily_blueprint_id', String(bp.id));
                      localStorage.setItem('cognitiveqp_blueprint', JSON.stringify(bp.blueprint_json));
                      navigate('/blueprint');
                    }}
                  >
                    Edit
                  </Button>
                  <Button
                    onClick={() => {
                      localStorage.setItem('cognily_blueprint_id', String(bp.id));
                      localStorage.setItem('cognitiveqp_blueprint', JSON.stringify(bp.blueprint_json));
                      navigate('/generate');
                    }}
                  >
                    Generate
                  </Button>
                </div>
              </CardContent>
            </Card>
          );
        })}
      </div>
    </div>
  );
}
