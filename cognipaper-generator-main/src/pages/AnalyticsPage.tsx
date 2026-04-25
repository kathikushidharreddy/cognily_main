import { useEffect, useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell, Legend } from 'recharts';
import { Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import { apiFetch } from '@/lib/apiClient';
import { bloomColors, difficultyColors } from '@/lib/mockData';

type DistRow = { name: string; value: number };

export default function AnalyticsPage() {
  const [overview, setOverview] = useState<{ total_questions: number; total_source_papers: number; total_generated_papers: number } | null>(
    null
  );
  const [bloomData, setBloomData] = useState<DistRow[]>([]);
  const [diffData, setDiffData] = useState<DistRow[]>([]);
  const [topicData, setTopicData] = useState<DistRow[]>([]);
  const [questionTypeData, setQuestionTypeData] = useState<DistRow[]>([]);
  const [recentActivity, setRecentActivity] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      try {
        const [
          ov,
          bloom,
          diff,
          topics,
          questionTypes,
          activity
        ] = await Promise.all([
          apiFetch<{ total_questions: number; total_source_papers: number; total_generated_papers: number }>(
            '/api/analytics/overview'
          ),
          apiFetch<DistRow[]>('/api/analytics/bloom-distribution'),
          apiFetch<DistRow[]>('/api/analytics/difficulty-distribution'),
          apiFetch<DistRow[]>('/api/analytics/topic-distribution'),
          apiFetch<DistRow[]>('/api/analytics/question-type-distribution'),
          apiFetch<any[]>('/api/analytics/recent-activity'),
        ]);
        setOverview(ov);
        setBloomData(bloom.map((d) => ({ ...d, fill: bloomColors[d.name] || 'hsl(var(--chart-1))' })));
        setDiffData(diff.map((d) => ({ ...d, fill: difficultyColors[d.name] || 'hsl(var(--chart-2))' })));
        setTopicData(topics.map((d, i) => ({ ...d, fill: `hsl(${(i * 137.5) % 360}, 70%, 50%)` })));
        setQuestionTypeData(questionTypes.map((d, i) => ({ ...d, fill: `hsl(${(i * 90) % 360}, 60%, 50%)` })));
        setRecentActivity(activity);
      } catch (e) {
        toast.error(e instanceof Error ? e.message : 'Failed to load analytics');
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  if (loading) {
    return (
      <div className="page-container flex items-center gap-2 text-muted-foreground">
        <Loader2 className="h-5 w-5 animate-spin" /> Loading analytics…
      </div>
    );
  }

  return (
    <div className="page-container animate-fade-in">
      <div>
        <h1 className="page-title">Analytics</h1>
        <p className="page-subtitle">Visual overview of your question database</p>
      </div>

      {overview && (
        <div className="grid grid-cols-3 gap-4 mb-6">
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-medium">Questions</CardTitle>
            </CardHeader>
            <CardContent className="text-2xl font-semibold">{overview.total_questions}</CardContent>
          </Card>
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-medium">Source uploads</CardTitle>
            </CardHeader>
            <CardContent className="text-2xl font-semibold">{overview.total_source_papers}</CardContent>
          </Card>
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-medium">Generated papers</CardTitle>
            </CardHeader>
            <CardContent className="text-2xl font-semibold">{overview.total_generated_papers}</CardContent>
          </Card>
        </div>
      )}

      <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6">
        <Card>
          <CardHeader>
            <CardTitle className="text-sm font-medium">Bloom&apos;s Taxonomy Distribution</CardTitle>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={200}>
              <PieChart>
                <Pie
                  data={bloomData}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  outerRadius={60}
                  label={({ name, value }) => `${name}: ${value}`}
                >
                  {bloomData.map((entry, i) => (
                    <Cell key={i} fill={entry.fill} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-sm font-medium">Difficulty Distribution</CardTitle>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={200}>
              <PieChart>
                <Pie
                  data={diffData}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  outerRadius={60}
                  label={({ name, value }) => `${name}: ${value}`}
                >
                  {diffData.map((entry, i) => (
                    <Cell key={i} fill={entry.fill} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-sm font-medium">Topic Distribution</CardTitle>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={200}>
              <PieChart>
                <Pie
                  data={topicData.slice(0, 8)}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  outerRadius={60}
                  label={({ name, value }) => `${name}: ${value}`}
                >
                  {topicData.slice(0, 8).map((entry, i) => (
                    <Cell key={i} fill={entry.fill} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-sm font-medium">Question Type Distribution</CardTitle>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={200}>
              <PieChart>
                <Pie
                  data={questionTypeData}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  outerRadius={60}
                  label={({ name, value }) => `${name}: ${value}`}
                >
                  {questionTypeData.map((entry, i) => (
                    <Cell key={i} fill={entry.fill} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Recent Activity</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-3">
            {recentActivity.length === 0 ? (
              <p className="text-muted-foreground text-sm">No recent activity</p>
            ) : (
              recentActivity.slice(0, 10).map((activity, i) => (
                <div key={i} className="flex items-start gap-3 p-3 rounded-lg border">
                  <div className={`h-2 w-2 rounded-full mt-2 ${
                    activity.type === 'upload' ? 'bg-blue-500' : 'bg-green-500'
                  }`} />
                  <div className="flex-1">
                    <p className="text-sm font-medium">{activity.title}</p>
                    <p className="text-xs text-muted-foreground">{activity.details}</p>
                    <p className="text-xs text-muted-foreground">
                      {activity.timestamp ? new Date(activity.timestamp).toLocaleString() : 'Unknown time'}
                    </p>
                  </div>
                </div>
              ))
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
