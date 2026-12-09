import { useEffect, useRef } from 'react';
import ChatMessage from './ChatMessage';
import LoadingIndicator from './LoadingIndicator';
import WelcomeScreen from './WelcomeScreen';

export default function ChatWindow({
  messages = [],
  isLoading = false,
  onSelectPrompt,
  onOpenGraphWithExpr,
  onOpenReasoning,
  onRetry,
  onOpenSettings,
}) {
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages.length, isLoading]);

  if (!messages || messages.length === 0) {
    return (
      <div className="flex-1 overflow-y-auto">
        <WelcomeScreen
          onSelectPrompt={onSelectPrompt}
          onOpenGraphWithExpr={onOpenGraphWithExpr}
          onOpenReasoning={onOpenReasoning}
        />
      </div>
    );
  }

  return (
    <div className="flex-1 overflow-y-auto px-3 py-5 sm:px-6">
      <div className="mx-auto max-w-4xl space-y-5">
        {messages.map((msg) => (
          <ChatMessage
            key={msg.id}
            message={msg}
            onFollowUpClick={(q) => onSelectPrompt?.(q)}
            onRetry={onRetry}
            onOpenSettings={onOpenSettings}
          />
        ))}
        {isLoading && <LoadingIndicator />}
        <div ref={bottomRef} />
      </div>
    </div>
  );
}
