import { User, Bot, AlertCircle, ChevronDown, ChevronUp } from 'lucide-react';
import { useState } from 'react';
import { cn, getStatusColor } from '../../lib/utils';
import type { ChatMessageItem } from '../../hooks/useChat';
import type { ChatAction } from '../../types';

interface MessageBubbleProps {
  message: ChatMessageItem;
  onActionClick?: (action: ChatAction) => void;
}

export default function MessageBubble({ message, onActionClick }: MessageBubbleProps) {
  const [showContent, setShowContent] = useState(false);
  const isUser = message.role === 'user';
  const isError = message.role === 'system' && message.content.startsWith('Error');

  return (
    <div className={cn('flex gap-3', isUser ? 'flex-row-reverse' : '')}>
      {/* Avatar */}
      <div
        className={cn(
          'h-8 w-8 rounded-full flex items-center justify-center flex-shrink-0',
          isUser ? 'bg-primary-100 text-primary-600' : 'bg-gray-100 text-gray-600',
          isError && 'bg-red-100 text-red-600'
        )}
      >
        {isUser ? <User className="h-4 w-4" /> : isError ? <AlertCircle className="h-4 w-4" /> : <Bot className="h-4 w-4" />}
      </div>

      {/* Message content */}
      <div className={cn('flex-1 max-w-[80%]', isUser ? 'text-right' : '')}>
        <div
          className={cn(
            'inline-block px-4 py-2 rounded-lg text-sm',
            isUser
              ? 'bg-primary-600 text-white'
              : isError
              ? 'bg-red-50 text-red-700 border border-red-200'
              : 'bg-gray-100 text-gray-900'
          )}
        >
          <p className="whitespace-pre-wrap">{message.content}</p>
        </div>

        {/* Section content (collapsible) */}
        {message.sectionContent && (
          <div className="mt-2">
            <button
              onClick={() => setShowContent(!showContent)}
              className="flex items-center gap-1 text-sm text-primary-600 hover:text-primary-700"
            >
              {showContent ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
              {showContent ? 'Hide' : 'Show'} generated content
            </button>
            {showContent && (
              <div className="mt-2 p-4 bg-gray-50 rounded-lg border text-sm">
                <div className="flex items-center gap-2 mb-2">
                  <span className="font-medium">Section: {message.sectionType}</span>
                  {message.metadata?.compliance_score !== undefined && (
                    <span className={cn(
                      'px-2 py-0.5 rounded text-xs font-medium',
                      Number(message.metadata.compliance_score) >= 80
                        ? 'bg-green-100 text-green-700'
                        : Number(message.metadata.compliance_score) >= 50
                        ? 'bg-yellow-100 text-yellow-700'
                        : 'bg-red-100 text-red-700'
                    )}>
                      Score: {Number(message.metadata.compliance_score).toFixed(1)}%
                    </span>
                  )}
                </div>
                <pre className="whitespace-pre-wrap font-sans text-gray-700">{message.sectionContent}</pre>
              </div>
            )}
          </div>
        )}

        {/* Review results */}
        {message.reviewResults && message.reviewResults.length > 0 && (
          <div className="mt-2 p-3 bg-yellow-50 rounded-lg border border-yellow-200 text-sm">
            <p className="font-medium text-yellow-800 mb-2">Review Issues ({message.reviewResults.length})</p>
            <ul className="space-y-1">
              {(message.reviewResults as Array<{ rule_name?: string; suggestion?: string }>).slice(0, 5).map((result, idx) => (
                <li key={idx} className="text-yellow-700">
                  • {result.rule_name || 'Issue'}: {result.suggestion || 'Please review'}
                </li>
              ))}
              {message.reviewResults.length > 5 && (
                <li className="text-yellow-600 italic">...and {message.reviewResults.length - 5} more</li>
              )}
            </ul>
          </div>
        )}

        {/* Actions */}
        {message.actions && message.actions.length > 0 && (
          <div className="mt-2 flex flex-wrap gap-2">
            {message.actions.map((action, idx) => (
              <button
                key={idx}
                onClick={() => onActionClick?.(action)}
                className="px-3 py-1.5 text-sm bg-white border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
              >
                {action.label}
              </button>
            ))}
          </div>
        )}

        {/* Timestamp */}
        <p className="mt-1 text-xs text-gray-400">
          {message.timestamp.toLocaleTimeString()}
        </p>
      </div>
    </div>
  );
}
