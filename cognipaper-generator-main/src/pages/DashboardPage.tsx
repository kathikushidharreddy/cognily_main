import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Upload, FileText, Database, BarChart3, Loader2 } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip, Legend } from 'recharts';
import { toast } from 'sonner';
import { apiFetch } from '@/lib/apiClient';
import { bloomColors, difficultyColors } from '@/lib/mockData';

type DistRow = { name: string; value: number; fill?: string };

export default function DashboardPage() {
  const [overview, setOverview] = useState<{
    total_questions: number;
    total_source_papers: number;
    total_generated_papers: number;
  } | null>(null);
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
        toast.error(e instanceof Error ? e.message : 'Failed to load dashboard');
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  if (loading) {
    return (
      <div className="page-container flex items-center gap-2 text-muted-foreground">
        <Loader2 className="h-5 w-5 animate-spin" /> Loading dashboard…
      </div>
    );
  }

  return (
    <div className="page-container animate-fade-in">
      <div>
        <h1 className="page-title">Dashboard</h1>
        <p className="page-subtitle">Overview of your question paper system</p>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {[
          { label: 'Source uploads', value: overview?.total_source_papers ?? 0, icon: Upload },
          { label: 'Total Questions', value: overview?.total_questions ?? 0, icon: Database },
          { label: 'Generated papers', value: overview?.total_generated_papers ?? 0, icon: FileText },
          { label: 'Topics covered', value: topicData.length, icon: BarChart3 },
        ].map((s) => (
          <div key={s.label} className="stat-card">
            <div className="flex items-center gap-3 mb-2">
              <div className="h-8 w-8 rounded-lg bg-primary/10 flex items-center justify-center">
                <s.icon className="h-4 w-4 text-primary" />
              </div>
            </div>
            <p className="text-2xl font-semibold">{s.value}</p>
            <p className="text-xs text-muted-foreground">{s.label}</p>
          </div>
        ))}
      </div>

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
                  data={topicData.slice(0, 8)} // Show top 8 topics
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

      <div className="flex gap-3">
        <Link to="/upload">
          <Button className="gap-2">
            <Upload className="h-4 w-4" /> Upload Papers
          </Button>
        </Link>
        <Link to="/generate">
          <Button variant="outline" className="gap-2">
            <FileText className="h-4 w-4" /> Generate Paper
          </Button>
        </Link>
      </div>
    </div>
  );
}
