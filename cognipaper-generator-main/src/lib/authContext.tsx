import { createContext, useContext, useState, ReactNode, useCallback, useEffect } from 'react';
import { apiJson, clearAuth, getApiBase, getToken, setAuth } from '@/lib/apiClient';

export interface User {
  id: number;
  email: string;
  name: string;
  role: 'admin' | 'faculty';
  collegeCode: string;
  collegeName: string;
}

interface AuthContextType {
  user: User | null;
  login: (email: string, password: string) => Promise<boolean>;
  bypassDemoLogin: (role?: 'admin' | 'faculty') => void;
  registerCollege: (college: { name: string; code: string; email: string }, password: string) => Promise<boolean>;
  registerUser: (data: { name: string; email: string; role: 'admin' | 'faculty'; collegeCode: string; password: string }) => Promise<boolean>;
  logout: () => void;
  isAuthenticated: boolean;
}

const AuthContext = createContext<AuthContextType | null>(null);

const USER_KEY = 'cognily_user';

function mapApiUser(u: Record<string, unknown>): User {
  return {
    id: Number(u.id),
    email: String(u.email),
    name: String(u.full_name ?? u.name ?? ''),
    role: u.role === 'admin' ? 'admin' : 'faculty',
    collegeCode: String(u.college_code ?? ''),
    collegeName: String(u.college_name ?? ''),
  };
}

function decodeJwtClaims(token: string): Record<string, unknown> | null {
  try {
    const parts = token.split('.');
    if (parts.length < 2) return null;
    const payload = parts[1].replace(/-/g, '+').replace(/_/g, '/');
    const normalized = payload.padEnd(Math.ceil(payload.length / 4) * 4, '=');
    const decoded = atob(normalized);
    return JSON.parse(decoded) as Record<string, unknown>;
  } catch {
    return null;
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(() => {
    const token = getToken();
    const stored = localStorage.getItem(USER_KEY);
    if (!token || !stored) {
      if (stored) localStorage.removeItem(USER_KEY);
      return null;
    }
    try {
      return JSON.parse(stored) as User;
    } catch {
      return null;
    }
  });

  const logout = useCallback(() => {
    setUser(null);
    clearAuth();
  }, []);

  const bypassDemoLogin = useCallback((role: 'admin' | 'faculty' = 'admin') => {
    const demoUser: User = {
      id: role === 'admin' ? 9991 : 9992,
      email: role === 'admin' ? 'demo_admin@cognily.test' : 'demo_teacher@cognily.test',
      name: role === 'admin' ? 'Demo Admin' : 'Demo Teacher',
      role,
      collegeCode: 'DEMO',
      collegeName: 'Cognily Demo College',
    };
    // Client-only demo token for bypass mode.
    setAuth('demo-bypass-token', JSON.stringify(demoUser));
    setUser(demoUser);
  }, []);

  useEffect(() => {
    const onExpired = () => {
      setUser(null);
      localStorage.removeItem(USER_KEY);
    };
    window.addEventListener('cognily:auth-expired', onExpired);
    return () => window.removeEventListener('cognily:auth-expired', onExpired);
  }, []);

  const login = async (email: string, password: string): Promise<boolean> => {
    try {
      const body = new URLSearchParams();
      body.set('username', email);
      body.set('password', password);

      const res = await fetch(`${getApiBase()}/api/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body: body.toString(),
      });
      if (!res.ok) return false;

      const data = (await res.json()) as { access_token: string };
      const claims = decodeJwtClaims(data.access_token);
      const role = claims?.role === 'admin' ? 'admin' : 'faculty';
      const mapped: User = {
        id: Number(claims?.sub ?? 0),
        email,
        name: role === 'admin' ? 'Demo Admin' : 'Demo User',
        role,
        collegeCode: String(claims?.college_id ?? ''),
        collegeName: '',
      };

      setAuth(data.access_token, JSON.stringify(mapped));
      setUser(mapped);
      return true;
    } catch {
      return false;
    }
  };

  const registerCollege = async (
    college: { name: string; code: string; email: string },
    password: string
  ): Promise<boolean> => {
    try {
      await apiJson('/api/auth/register/college', 'POST', {
        name: college.name,
        admin_name: college.code || 'Admin',
        admin_email: college.email,
        admin_password: password,
      });
      return true;
    } catch {
      return false;
    }
  };

  const registerUser = async (data: {
    name: string;
    email: string;
    role: 'admin' | 'faculty';
    collegeCode: string;
    password: string;
  }): Promise<boolean> => {
    try {
      await apiJson('/api/auth/register/user', 'POST', {
        name: data.name,
        email: data.email,
        password: data.password,
        role: data.role === 'admin' ? 'teacher' : 'teacher',
      });
      return true;
    } catch {
      return false;
    }
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        login,
        bypassDemoLogin,
        registerCollege,
        registerUser,
        logout,
        isAuthenticated: !!user && !!getToken(),
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}
