import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  Brain, FileText, Shield, Sparkles, ArrowRight, Upload, Search,
  ClipboardList, BarChart3, Users, GraduationCap, Building2, CheckCircle2,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { useAuth } from '@/lib/authContext';

const features = [
  { icon: FileText, title: 'Automated Paper Generation', desc: 'Generate complete exam papers instantly based on customizable patterns and constraints.' },
  { icon: Brain, title: "Bloom's Taxonomy Alignment", desc: 'Ensure cognitive balance across remembering, understanding, applying, and higher-order thinking levels.' },
  { icon: Sparkles, title: 'Smart Question Extraction', desc: 'Upload past papers and automatically extract and structure questions into a usable dataset.' },
  { icon: Shield, title: 'Duplicate Detection', desc: 'Avoid repetition using intelligent similarity detection and structured filtering.' },
  { icon: ClipboardList, title: 'Blueprint-Based Design', desc: 'Create exam patterns with marks distribution, sections, and topic coverage control.' },
];

const steps = [
  { icon: Upload, label: 'Upload previous question papers' },
  { icon: Search, label: 'Extract and structure questions' },
  { icon: ClipboardList, label: 'Define blueprint and constraints' },
  { icon: FileText, label: 'Generate optimized question paper' },
];

const benefits = [
  'Reduces manual effort and time',
  'Ensures fairness and consistency',
  'Improves assessment quality',
  'Leverages existing academic data',
];

const targetUsers = [
  { icon: GraduationCap, label: 'Faculty & Professors' },
  { icon: Building2, label: 'Academic Institutions' },
  { icon: Users, label: 'Examination Boards' },
];

const fadeUp = { hidden: { opacity: 0, y: 20 }, visible: { opacity: 1, y: 0 } };

export default function LandingPage() {
  const { isAuthenticated } = useAuth();

  return (
    <div className="min-h-screen bg-background">
      {/* Nav */}
      <nav className="flex items-center justify-between px-6 md:px-12 py-4 border-b bg-card/50 backdrop-blur-sm sticky top-0 z-40">
        <span className="text-lg font-semibold tracking-tight">Cognily</span>
        <div className="flex items-center gap-2">
          {isAuthenticated ? (
            <Link to="/dashboard"><Button size="sm">Dashboard</Button></Link>
          ) : (
            <>
              <Link to="/login"><Button variant="ghost" size="sm">Login</Button></Link>
              <Link to="/register/college"><Button size="sm">Get Started</Button></Link>
            </>
          )}
        </div>
      </nav>

      {/* Hero */}
      <section className="px-6 md:px-12 py-24 md:py-36 max-w-4xl mx-auto text-center">
        <motion.div initial="hidden" animate="visible" variants={fadeUp} transition={{ duration: 0.5 }}>
          <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-primary/10 text-primary text-xs font-medium mb-6">
            <Sparkles className="h-3.5 w-3.5" /> Intelligent Question Paper Generation, Redefined.
          </div>
          <h1 className="text-4xl md:text-6xl font-bold tracking-tight leading-tight mb-6">
            AI-Powered Question
            <br />
            <span className="gradient-text">Paper Generation</span>
          </h1>
          <p className="text-muted-foreground text-lg md:text-xl max-w-2xl mx-auto mb-10">
            Design balanced, secure, and cognitively aligned examination papers in seconds using data-driven intelligence.
          </p>
          <div className="flex flex-wrap gap-3 justify-center">
            <Link to={isAuthenticated ? '/dashboard' : '/register/college'}>
              <Button size="lg" className="gap-2">Get Started <ArrowRight className="h-4 w-4" /></Button>
            </Link>
            <Link to="/register/user">
              <Button size="lg" variant="outline" className="gap-2">Join College</Button>
            </Link>
            {!isAuthenticated && (
              <Link to="/login">
                <Button size="lg" variant="ghost">Login</Button>
              </Link>
            )}
          </div>
        </motion.div>
      </section>

      {/* Features */}
      <section className="px-6 md:px-12 py-20 bg-muted/30">
        <div className="max-w-5xl mx-auto">
          <h2 className="text-2xl md:text-3xl font-semibold text-center mb-4 tracking-tight">Powerful Features</h2>
          <p className="text-muted-foreground text-center mb-12 max-w-xl mx-auto">Everything you need to create high-quality examination papers efficiently.</p>
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
            {features.map((f, i) => (
              <motion.div key={f.title} initial="hidden" animate="visible" variants={fadeUp} transition={{ delay: 0.08 * i, duration: 0.4 }}
                className="stat-card flex gap-4">
                <div className="h-10 w-10 rounded-lg bg-primary/10 flex items-center justify-center shrink-0">
                  <f.icon className="h-5 w-5 text-primary" />
                </div>
                <div>
                  <h3 className="font-medium mb-1">{f.title}</h3>
                  <p className="text-sm text-muted-foreground">{f.desc}</p>
                </div>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* How It Works */}
      <section className="px-6 md:px-12 py-20">
        <div className="max-w-3xl mx-auto text-center">
          <h2 className="text-2xl md:text-3xl font-semibold mb-4 tracking-tight">How It Works</h2>
          <p className="text-muted-foreground mb-12">Four simple steps to generate your next exam paper.</p>
          <div className="grid sm:grid-cols-2 md:grid-cols-4 gap-6">
            {steps.map((s, i) => (
              <motion.div key={i} initial="hidden" animate="visible" variants={fadeUp} transition={{ delay: 0.1 * i, duration: 0.4 }}
                className="flex flex-col items-center gap-3">
                <div className="h-14 w-14 rounded-xl bg-primary/10 flex items-center justify-center">
                  <s.icon className="h-6 w-6 text-primary" />
                </div>
                <span className="text-xs font-bold text-primary">Step {i + 1}</span>
                <p className="text-sm text-muted-foreground">{s.label}</p>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* Why Cognily */}
      <section className="px-6 md:px-12 py-20 bg-muted/30">
        <div className="max-w-3xl mx-auto">
          <h2 className="text-2xl md:text-3xl font-semibold text-center mb-4 tracking-tight">Why Cognily?</h2>
          <p className="text-muted-foreground text-center mb-10">Built to transform how institutions create assessments.</p>
          <div className="grid sm:grid-cols-2 gap-4">
            {benefits.map((b, i) => (
              <motion.div key={i} initial="hidden" animate="visible" variants={fadeUp} transition={{ delay: 0.08 * i }}
                className="flex items-center gap-3 p-4 rounded-lg border bg-card">
                <CheckCircle2 className="h-5 w-5 text-primary shrink-0" />
                <span className="text-sm font-medium">{b}</span>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* Target Users */}
      <section className="px-6 md:px-12 py-20">
        <div className="max-w-3xl mx-auto text-center">
          <h2 className="text-2xl md:text-3xl font-semibold mb-4 tracking-tight">Built For</h2>
          <div className="flex flex-wrap justify-center gap-6 mt-8">
            {targetUsers.map((t, i) => (
              <motion.div key={i} initial="hidden" animate="visible" variants={fadeUp} transition={{ delay: 0.1 * i }}
                className="flex flex-col items-center gap-3 p-6 rounded-xl border bg-card min-w-[160px]">
                <div className="h-12 w-12 rounded-full bg-primary/10 flex items-center justify-center">
                  <t.icon className="h-6 w-6 text-primary" />
                </div>
                <span className="text-sm font-medium">{t.label}</span>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="px-6 md:px-12 py-20 bg-muted/30">
        <div className="max-w-2xl mx-auto text-center">
          <h2 className="text-2xl md:text-3xl font-semibold mb-4 tracking-tight">Ready to get started?</h2>
          <p className="text-muted-foreground mb-8">Register your institution and start generating smarter exam papers today.</p>
          <Link to="/register/college">
            <Button size="lg" className="gap-2">Register Your College <ArrowRight className="h-4 w-4" /></Button>
          </Link>
        </div>
      </section>

      {/* Footer */}
      <footer className="px-6 md:px-12 py-8 border-t text-center">
        <p className="text-sm text-muted-foreground">Cognily © {new Date().getFullYear()}</p>
        <p className="text-xs text-muted-foreground mt-1">Built for smarter assessments</p>
      </footer>
    </div>
  );
}
