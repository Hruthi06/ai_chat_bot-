import { useState } from 'react';
import ChatInput from '../components/ChatInput';
import ChatWindow from '../components/ChatWindow';
import { extractApiError, sendChat, uploadImageQuestion } from '../services/api';

export default function ChatPage({
  conversation,
  onAddMessage,
  onUpdateMessage,
  learningMode,
  domainMode,
  onChangeDomainMode,
  onOpenGraphWithExpr,
  onOpenReasoning,
  onOpenSettings,
}) {
  const [isLoading, setIsLoading] = useState(false);
  const messages = conversation?.messages || [];

  const submitPrompt = async ({ text, image }, overrideDomainMode = null) => {
    if (!conversation?.id || isLoading) return;
    const activeDomain = overrideDomainMode || domainMode;

    const userMsgId = `msg_${Date.now()}_u`;
    const userMsg = {
      id: userMsgId,
      role: 'user',
      content: text || (image ? 'Solve the question shown in this image.' : ''),
      imageUrl: image?.previewUrl || null,
      createdAt: new Date().toISOString(),
    };
    onAddMessage(conversation.id, userMsg);
    setIsLoading(true);

    try {
      let resultData;
      if (image?.file) {
        resultData = await uploadImageQuestion({
          file: image.file,
          note: text,
          domainHint: activeDomain,
        });
      } else {
        const priorHistory = messages
          .filter((m) => !m.error && m.content)
          .slice(-12)
          .map((m) => ({
            role: m.role,
            content:
              m.role === 'assistant' && m.data
                ? `${m.data.explanation || ''}\nAnswer: ${m.data.answer || ''}`
                : m.content,
          }));
        resultData = await sendChat({
          message: text,
          history: priorHistory,
          learningMode,
          domainMode: activeDomain,
        });
      }

      onAddMessage(conversation.id, {
        id: `msg_${Date.now()}_a`,
        role: 'assistant',
        content: resultData.answer || resultData.explanation || '',
        data: resultData,
        sourceRequest: { text, domainMode: activeDomain },
        createdAt: new Date().toISOString(),
      });
    } catch (err) {
      onAddMessage(conversation.id, {
        id: `msg_${Date.now()}_err`,
        role: 'assistant',
        content: '',
        error: extractApiError(err),
        sourceRequest: { text, domainMode: activeDomain },
        createdAt: new Date().toISOString(),
      });
    } finally {
      setIsLoading(false);
    }
  };

  const handleRetry = async (failedOrOldMsg) => {
    if (!conversation?.id || isLoading) return;
    const req = failedOrOldMsg.sourceRequest;
    if (!req?.text) return;

    setIsLoading(true);
    try {
      const priorHistory = messages
        .filter((m) => m.id !== failedOrOldMsg.id && !m.error && m.content)
        .slice(-12)
        .map((m) => ({
          role: m.role,
          content:
            m.role === 'assistant' && m.data
              ? `${m.data.explanation || ''}\nAnswer: ${m.data.answer || ''}`
              : m.content,
        }));
      const resultData = await sendChat({
        message: req.text,
        history: priorHistory,
        learningMode,
        domainMode: req.domainMode || domainMode,
      });
      onUpdateMessage(conversation.id, failedOrOldMsg.id, {
        error: null,
        content: resultData.answer || resultData.explanation || '',
        data: resultData,
      });
    } catch (err) {
      onUpdateMessage(conversation.id, failedOrOldMsg.id, {
        error: extractApiError(err),
      });
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="flex h-full flex-col min-h-0">
      <ChatWindow
        messages={messages}
        isLoading={isLoading}
        onSelectPrompt={(prompt, forcedDomain) => {
          if (forcedDomain) onChangeDomainMode?.(forcedDomain);
          submitPrompt({ text: prompt, image: null }, forcedDomain);
        }}
        onOpenGraphWithExpr={onOpenGraphWithExpr}
        onOpenReasoning={onOpenReasoning}
        onRetry={handleRetry}
        onOpenSettings={onOpenSettings}
      />
      <ChatInput
        onSend={submitPrompt}
        isLoading={isLoading}
        domainMode={domainMode}
        onChangeDomainMode={onChangeDomainMode}
      />
    </div>
  );
}
