import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '@/lib/authContext';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { toast } from 'sonner';

export default function RegisterCollegePage() {
  const [name, setName] = useState('');
  const [code, setCode] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [loading, setLoading] = useState(false);
  const { registerCollege } = useAuth();
  const navigate = useNavigate();

  const generateCode = () => {
    const generated = name.replace(/[^a-zA-Z]/g, '').substring(0, 4).toUpperCase() + Math.floor(100 + Math.random() * 900);
    setCode(generated);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name || !code || !email || !password) {
      toast.error('Please fill in all fields');
      return;
    }
    if (password !== confirm) {
      toast.error('Passwords do not match');
      return;
    }
    if (password.length < 6) {
      toast.error('Password must be at least 6 characters');
      return;
    }
    setLoading(true);
    const success = await registerCollege({ name, code, email }, password);
    setLoading(false);
    if (success) {
      toast.success('College registered successfully! You can now log in.');
      navigate('/login');
    } else {
      toast.error('College code or email already exists');
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-background px-4">
      <Card className="w-full max-w-md">
        <CardHeader className="text-center">
          <CardTitle className="text-xl">Register Your College</CardTitle>
          <CardDescription>Onboard your institution to Cognily</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="collegeName">College Name</Label>
              <Input id="collegeName" placeholder="e.g. Springfield University" value={name}
                onChange={e => setName(e.target.value)} onBlur={() => !code && name && generateCode()} />
            </div>
            <div className="space-y-2">
              <Label htmlFor="collegeCode">College Code</Label>
              <div className="flex gap-2">
                <Input id="collegeCode" placeholder="e.g. SPRI123" value={code} onChange={e => setCode(e.target.value.toUpperCase())} />
                <Button type="button" variant="outline" size="sm" onClick={generateCode} className="shrink-0">Generate</Button>
              </div>
            </div>
            <div className="space-y-2">
              <Label htmlFor="collegeEmail">Official Email</Label>
              <Input id="collegeEmail" type="email" placeholder="admin@institution.edu" value={email} onChange={e => setEmail(e.target.value)} />
            </div>
            <div className="space-y-2">
              <Label htmlFor="collegePwd">Password</Label>
              <Input id="collegePwd" type="password" placeholder="••••••••" value={password} onChange={e => setPassword(e.target.value)} />
            </div>
            <div className="space-y-2">
              <Label htmlFor="collegeConfirm">Confirm Password</Label>
              <Input id="collegeConfirm" type="password" placeholder="••••••••" value={confirm} onChange={e => setConfirm(e.target.value)} />
            </div>
            <Button type="submit" className="w-full" disabled={loading}>
              {loading ? 'Registering…' : 'Register College'}
            </Button>
          </form>
          <p className="text-center text-sm text-muted-foreground mt-4">
            Already registered? <Link to="/login" className="text-primary hover:underline">Login</Link>
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
