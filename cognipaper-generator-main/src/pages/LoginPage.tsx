import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '@/lib/authContext';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { toast } from 'sonner';

export default function LoginPage() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const { login, bypassDemoLogin } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email || !password) {
      toast.error('Please fill in all fields');
      return;
    }
    setLoading(true);
    const success = await login(email, password);
    setLoading(false);
    if (success) {
      toast.success('Welcome back!');
      navigate('/dashboard');
    } else {
      toast.error('Invalid email or password');
    }
  };

  const useDemo = (kind: 'admin' | 'teacher' | 'student') => {
    const password = 'Demo@1234';
    if (kind === 'admin') {
      setEmail('demo_admin@cognily.test');
      setPassword(password);
      return;
    }
    if (kind === 'teacher') {
      setEmail('demo_teacher@cognily.test');
      setPassword(password);
      return;
    }
    setEmail('demo_student@cognily.test');
    setPassword(password);
  };

  const handleBypassDemo = () => {
    bypassDemoLogin('admin');
    toast.success('Demo bypass login enabled');
    navigate('/dashboard');
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-background px-4">
      <Card className="w-full max-w-sm">
        <CardHeader className="text-center">
          <CardTitle className="text-xl">Cognily</CardTitle>
          <CardDescription>Sign in to continue</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="email">Email</Label>
              <Input id="email" type="email" placeholder="you@institution.edu" value={email} onChange={(e) => setEmail(e.target.value)} />
            </div>
            <div className="space-y-2">
              <Label htmlFor="password">Password</Label>
              <Input id="password" type="password" placeholder="••••••••" value={password} onChange={(e) => setPassword(e.target.value)} />
            </div>
            <Button type="submit" className="w-full" disabled={loading}>
              {loading ? 'Signing in…' : 'Sign In'}
            </Button>
            <div className="grid grid-cols-1 gap-2 pt-2">
              <Button type="button" variant="secondary" onClick={handleBypassDemo}>
                Demo Bypass (No Credentials)
              </Button>
              <Button type="button" variant="outline" onClick={() => useDemo('admin')}>
                Use Demo Admin
              </Button>
              <Button type="button" variant="outline" onClick={() => useDemo('teacher')}>
                Use Demo Teacher
              </Button>
              <Button type="button" variant="outline" onClick={() => useDemo('student')}>
                Use Demo Student
              </Button>
            </div>
          </form>
          <div className="mt-4 text-center text-sm text-muted-foreground space-y-1">
            <p>
              <Link to="/register/college" className="text-primary hover:underline">
                Register College
              </Link>
            </p>
            <p>
              <Link to="/register/user" className="text-primary hover:underline">
                Join a College
              </Link>
            </p>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
