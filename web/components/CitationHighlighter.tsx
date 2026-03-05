/**
 * Citation highlighter component that highlights [Chunk N] references in text.
 */

import { useMemo } from 'react';

interface CitationHighlighterProps {
  content: string;
  citations?: number[];
}

export const CitationHighlighter = ({ content, citations = [] }: CitationHighlighterProps) => {
  const highlightedParts = useMemo(() => {
    if (!content) return [];

    const parts: Array<{ text: string; isCitation: boolean; number?: number }> = [];
    const regex = /\[Chunk (\d+)\]/g;
    let lastIndex = 0;
    let match;

    while ((match = regex.exec(content)) !== null) {
      // Add text before citation
      if (match.index > lastIndex) {
        parts.push({
          text: content.substring(lastIndex, match.index),
          isCitation: false,
        });
      }

      // Add citation
      parts.push({
        text: match[0],
        isCitation: true,
        number: parseInt(match[1]),
      });

      lastIndex = regex.lastIndex;
    }

    // Add remaining text
    if (lastIndex < content.length) {
      parts.push({
        text: content.substring(lastIndex),
        isCitation: false,
      });
    }

    return parts;
  }, [content]);

  return (
    <div className="text-sm">
      {highlightedParts.map((part, idx) =>
        part.isCitation ? (
          <span
            key={idx}
            className="bg-yellow-200 font-semibold px-1 rounded cursor-pointer hover:bg-yellow-300"
            title={`Citation to chunk ${part.number}`}
          >
            {part.text}
          </span>
        ) : (
          <span key={idx}>{part.text}</span>
        )
      )}
    </div>
  );
};
