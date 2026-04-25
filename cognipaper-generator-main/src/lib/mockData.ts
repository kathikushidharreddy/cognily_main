export interface Question {
  id: string;
  question_text: string;
  marks: number;
  unit: string;
  bloom_level: 'Remember' | 'Understand' | 'Apply' | 'Analyze' | 'Evaluate' | 'Create';
  difficulty: 'Easy' | 'Medium' | 'Hard';
  included: boolean;
  flagged: boolean;
  source_paper?: string;
}

export interface Paper {
  id: string;
  name: string;
  uploaded_at: string;
  status: 'uploading' | 'processing' | 'done' | 'error';
  questions_extracted: number;
  progress: number;
}

export interface Blueprint {
  total_marks: number;
  sections: { name: string; marks_per_question: number; count: number }[];
  or_questions: boolean;
  bloom_distribution: Record<string, number>;
  difficulty_distribution: Record<string, number>;
}

export const mockQuestions: Question[] = [
  { id: '1', question_text: 'Define the concept of Object-Oriented Programming and list its four pillars.', marks: 2, unit: 'Unit 1', bloom_level: 'Remember', difficulty: 'Easy', included: true, flagged: false, source_paper: 'CS301_2023' },
  { id: '2', question_text: 'Explain the difference between abstraction and encapsulation with real-world examples.', marks: 5, unit: 'Unit 1', bloom_level: 'Understand', difficulty: 'Medium', included: true, flagged: false, source_paper: 'CS301_2023' },
  { id: '3', question_text: 'Write a program to implement inheritance using a Vehicle class hierarchy.', marks: 10, unit: 'Unit 2', bloom_level: 'Apply', difficulty: 'Medium', included: true, flagged: false, source_paper: 'CS301_2022' },
  { id: '4', question_text: 'Analyze the time complexity of the given recursive Fibonacci implementation.', marks: 5, unit: 'Unit 3', bloom_level: 'Analyze', difficulty: 'Hard', included: true, flagged: false, source_paper: 'CS301_2022' },
  { id: '5', question_text: 'Compare and evaluate merge sort vs quick sort for different input distributions.', marks: 10, unit: 'Unit 3', bloom_level: 'Evaluate', difficulty: 'Hard', included: true, flagged: true, source_paper: 'CS301_2023' },
  { id: '6', question_text: 'Design a database schema for an online library management system.', marks: 10, unit: 'Unit 4', bloom_level: 'Create', difficulty: 'Hard', included: true, flagged: false, source_paper: 'CS301_2022' },
  { id: '7', question_text: 'List the properties of a Binary Search Tree.', marks: 2, unit: 'Unit 2', bloom_level: 'Remember', difficulty: 'Easy', included: true, flagged: false, source_paper: 'CS301_2023' },
  { id: '8', question_text: 'Describe how a hash table resolves collisions using chaining.', marks: 5, unit: 'Unit 2', bloom_level: 'Understand', difficulty: 'Medium', included: true, flagged: false, source_paper: 'CS301_2022' },
  { id: '9', question_text: 'Implement a stack using two queues and analyze the time complexity.', marks: 10, unit: 'Unit 2', bloom_level: 'Apply', difficulty: 'Medium', included: true, flagged: false, source_paper: 'CS301_2023' },
  { id: '10', question_text: 'What is polymorphism? Explain with an example.', marks: 5, unit: 'Unit 1', bloom_level: 'Understand', difficulty: 'Easy', included: true, flagged: false, source_paper: 'CS301_2022' },
  { id: '11', question_text: 'Evaluate the trade-offs between SQL and NoSQL databases for a social media application.', marks: 10, unit: 'Unit 4', bloom_level: 'Evaluate', difficulty: 'Hard', included: true, flagged: false, source_paper: 'CS301_2023' },
  { id: '12', question_text: 'Create an ER diagram for a hospital management system with at least 5 entities.', marks: 10, unit: 'Unit 4', bloom_level: 'Create', difficulty: 'Hard', included: true, flagged: false, source_paper: 'CS301_2022' },
  { id: '13', question_text: 'Define normalization and list its forms up to BCNF.', marks: 2, unit: 'Unit 4', bloom_level: 'Remember', difficulty: 'Easy', included: true, flagged: false, source_paper: 'CS301_2023' },
  { id: '14', question_text: 'Apply Dijkstra\'s algorithm to find the shortest path in the given weighted graph.', marks: 10, unit: 'Unit 3', bloom_level: 'Apply', difficulty: 'Medium', included: true, flagged: false, source_paper: 'CS301_2022' },
  { id: '15', question_text: 'Analyze the space complexity of BFS vs DFS traversal on a graph with V vertices and E edges.', marks: 5, unit: 'Unit 3', bloom_level: 'Analyze', difficulty: 'Hard', included: true, flagged: false, source_paper: 'CS301_2023' },
];

export const mockPapers: Paper[] = [
  { id: '1', name: 'CS301_EndSem_2023.pdf', uploaded_at: '2024-01-15', status: 'done', questions_extracted: 8, progress: 100 },
  { id: '2', name: 'CS301_MidSem_2023.pdf', uploaded_at: '2024-01-16', status: 'done', questions_extracted: 5, progress: 100 },
  { id: '3', name: 'CS301_EndSem_2022.pdf', uploaded_at: '2024-01-17', status: 'done', questions_extracted: 7, progress: 100 },
];

export const bloomColors: Record<string, string> = {
  Remember: 'hsl(var(--chart-1))',
  Understand: 'hsl(var(--chart-2))',
  Apply: 'hsl(var(--chart-3))',
  Analyze: 'hsl(var(--chart-4))',
  Evaluate: 'hsl(var(--chart-5))',
  Create: 'hsl(var(--chart-6))',
};

export const difficultyColors: Record<string, string> = {
  Easy: 'hsl(var(--success))',
  Medium: 'hsl(var(--warning))',
  Hard: 'hsl(var(--destructive))',
};

export function getBloomDistribution(questions: Question[]) {
  const levels = ['Remember', 'Understand', 'Apply', 'Analyze', 'Evaluate', 'Create'];
  return levels.map(level => ({
    name: level,
    value: questions.filter(q => q.bloom_level === level).length,
    fill: bloomColors[level],
  }));
}

export function getDifficultyDistribution(questions: Question[]) {
  const levels = ['Easy', 'Medium', 'Hard'];
  return levels.map(level => ({
    name: level,
    value: questions.filter(q => q.difficulty === level).length,
    fill: difficultyColors[level],
  }));
}

export function getUnitDistribution(questions: Question[]) {
  const units = [...new Set(questions.map(q => q.unit))].sort();
  return units.map(unit => ({
    name: unit,
    value: questions.filter(q => q.unit === unit).length,
  }));
}
