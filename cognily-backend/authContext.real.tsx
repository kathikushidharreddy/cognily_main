/**
 * authContext.real.tsx
 * 
 * Drop-in replacement for authContext.tsx to connect to the real backend.
 * Rename this file to authContext.tsx to switch from mock to real API.
 * 
 * Requires: VITE_API_BASE set in .env
 */

import { createContext, useContext, useState, ReactNode } from 'react';

const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000';

interface User {
  id: number;
  email: string;
  full_name: string;
  name: string; // alias for full_name for backward compat
  role: 'admin' | 'faculty';
  college_id: number;
  college_name: string;
  college_code: string;
  collegeCode: string; // alias
}

interface AuthContextType {
  user: User | null;
  token: string | null;
  login: (email: string, password: string) => Promise<boolean>;
  loginAsDemo: (role: 'admin' | 'faculty') => void;
  registerCollege: (college: { name: string; code: string; email: string }, password: string) => Promise<boolean>;
  registerUser: (data: { name: string; email: string; role: string; collegeCode: string; password: string }) => Promise<boolean>;
  logout: () => void;
  isAuthenticated: boolean;
  authHeader: () => Record<string, string>;
}

const AuthContext = createContext<AuthContextType | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(() => {
    const s = localStorage.getItem('cognily_user');
    return s ? JSON.parse(s) : null;
  });
  const [token, setToken] = useState<string | null>(() => localStorage.getItem('cognily_token'));

  const authHeader = () => token ? { Authorization: `Bearer ${token}` } : {};

  const login = async (email: string, password: string): Promise<boolean> => {
    const res = await fetch(`${API_BASE}/api/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password }),
    });
    if (!res.ok) return false;
    const data = await res.json();
    const u = { ...data.user, name: data.user.full_name, collegeCode: data.user.college_code };
    setUser(u);
    setToken(data.access_token);
    localStorage.setItem('cognily_user', JSON.stringify(u));
    localStorage.setItem('cognily_token', data.access_token);
    return true;
  };

  const loginAsDemo = (role: 'admin' | 'faculty') => {
    // Demo still uses mock - register a demo college first via the backend
    console.warn('Demo login not available with real backend. Use real credentials.');
  };

  const registerCollege = async (college: { name: string; code: string; email: string }, password: string): Promise<boolean> => {
    const res = await fetch(`${API_BASE}/api/auth/register-college`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ college_name: college.name, college_code: college.code, email: college.email, password }),
    });
    return res.ok;
  };

  const registerUser = async (data: { name: string; email: string; role: string; collegeCode: string; password: string }): Promise<boolean> => {
    const res = await fetch(`${API_BASE}/api/auth/register-user`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ full_name: data.name, email: data.email, password: data.password, role: data.role, college_code: data.collegeCode }),
    });
    return res.ok;
  };

  const logout = () => {
    setUser(null);
    setToken(null);
    localStorage.removeItem('cognily_user');
    localStorage.removeItem('cognily_token');
  };

  return (
    <AuthContext.Provider value={{ user, token, login, loginAsDemo, registerCollege, registerUser, logout, isAuthenticated: !!user, authHeader }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}
