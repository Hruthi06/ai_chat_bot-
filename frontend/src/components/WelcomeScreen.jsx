import {
  BarChart3,
  Calculator,
  Compass,
  Equal,
  FunctionSquare,
  MessageCircle,
} from 'lucide-react';
import PromptCard from './PromptCard';

const STARTER_PROMPTS = [
  {
    icon: Equal,
    title: 'Solve an equation',
    prompt: 'Solve 2x + 5 = 15',
    accent: 'indigo',
  },
  {
    icon: FunctionSquare,
    title: 'Calculus',
    prompt: 'Differentiate x^3 + 2x',
    accent: 'indigo',
  },
  {
    icon: Calculator,
    title: 'Calculate',
    prompt: 'What is 25% of 800?',
    accent: 'emerald',
  },
  {
    icon: Compass,
    title: 'Geometry',
    prompt: 'Explain the Pythagorean theorem',
    accent: 'indigo',
  },
  {
    icon: BarChart3,
    title: 'Statistics',
    prompt: 'Calculate the mean of these numbers: 10, 20, 30, 40',
    accent: 'emerald',
  },
  {
    icon: MessageCircle,
    title: 'Start chatting',
    prompt: 'Hi! What can you help me with?',
    accent: 'indigo',
  },
];

export default function WelcomeScreen({ onSelectPrompt }) {
  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col items-center justify-center px-4 py-10 sm:py-16">
      <h1 className="text-center text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl dark:text-white">
        Welcome to MathGenius AI
      </h1>
      <p className="mt-2 max-w-lg text-center text-sm text-slate-600 sm:text-base dark:text-slate-400">
        Ask any mathematical question, upload a problem image, or just say hello.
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
