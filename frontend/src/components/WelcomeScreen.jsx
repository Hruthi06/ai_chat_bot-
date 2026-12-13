import {
  Binary,
  BookOpen,
  Brain,
  Equal,
  GitBranch,
  MessageCircle,
} from 'lucide-react';
import PromptCard from './PromptCard';

const STARTER_PROMPTS = [
  {
    icon: GitBranch,
    title: 'Apply IF–THEN Rules',
    prompt: 'IF it rains THEN the ground gets wet. It rains. What happens?',
    accent: 'indigo',
  },
  {
    icon: Brain,
    title: 'Deductive Syllogism',
    prompt: 'All humans are mortal. Socrates is a human.',
    accent: 'indigo',
  },
  {
    icon: BookOpen,
    title: 'Search Knowledge Base',
    prompt: 'What is Forward Chaining?',
    accent: 'emerald',
  },
  {
    icon: Binary,
    title: 'Logical Comparison',
    prompt: 'A is taller than B. B is taller than C. Who is the tallest?',
    accent: 'indigo',
  },
  {
    icon: Equal,
    title: 'Math Reasoning',
    prompt: 'Solve 2x + 5 = 15',
    accent: 'emerald',
  },
  {
    icon: MessageCircle,
    title: 'Start Chatting',
    prompt: 'Hi! What can you help me with?',
    accent: 'indigo',
  },
];

export default function WelcomeScreen({ onSelectPrompt }) {
  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col items-center justify-center px-4 py-10 sm:py-16">
      <h1 className="text-center text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl dark:text-white">
        Welcome to Reasoning Chatbot
      </h1>
      <p className="mt-2 max-w-xl text-center text-sm text-slate-600 sm:text-base dark:text-slate-400">
        Ask simple questions, search the knowledge base, apply IF–THEN rules, and get step-by-step reasoning explanations.
      </p>

      <div className="mt-8 grid w-full grid-cols-1 gap-3.5 sm:grid-cols-2 lg:grid-cols-3">
        {STARTER_PROMPTS.map((item) => (
          <PromptCard
            key={item.title}
            icon={item.icon}
            title={item.title}
            prompt={item.prompt}
            accent={item.accent}
            onClick={() => onSelectPrompt?.(item.prompt)}
          />
        ))}
      </div>
    </div>
  );
}
