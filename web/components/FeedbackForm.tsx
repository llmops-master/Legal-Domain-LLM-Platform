/**
 * Feedback form component for collecting user ratings and corrections.
 */

import { useState } from 'react';

interface FeedbackFormProps {
  messageId: string;
  onFeedbackSubmit?: (rating: number, correction: string) => void;
}

export const FeedbackForm = ({ messageId, onFeedbackSubmit }: FeedbackFormProps) => {
  const [isOpen, setIsOpen] = useState(false);
  const [rating, setRating] = useState<number | null>(null);
  const [correction, setCorrection] = useState('');
  const [submitted, setSubmitted] = useState(false);

  const handleSubmit = () => {
    if (onFeedbackSubmit) {
      onFeedbackSubmit(rating || 0, correction);
    }
    setSubmitted(true);
    setTimeout(() => {
      setIsOpen(false);
      setSubmitted(false);
      setRating(null);
      setCorrection('');
    }, 2000);
  };

  if (submitted) {
    return <p className="text-xs text-green-600 mt-2">✓ Feedback submitted. Thank you!</p>;
  }

  if (!isOpen) {
    return (
      <button
        onClick={() => setIsOpen(true)}
        className="mt-2 text-xs text-blue-600 hover:underline"
      >
        Provide feedback
      </button>
    );
  }

  return (
    <div className="mt-3 pt-3 border-t border-gray-300 space-y-2">
      <p className="text-xs font-semibold">Was this response helpful?</p>
      <div className="flex gap-2">
        <button
          onClick={() => setRating(1)}
          className={`text-xl ${rating === 1 ? 'scale-125' : 'opacity-50'} cursor-pointer`}
        >
          👎
        </button>
        <button
          onClick={() => setRating(5)}
          className={`text-xl ${rating === 5 ? 'scale-125' : 'opacity-50'} cursor-pointer`}
        >
          👍
        </button>
      </div>

      <textarea
        value={correction}
        onChange={(e) => setCorrection(e.target.value)}
        placeholder="Enter any corrections or feedback (optional)..."
        className="w-full text-xs border rounded p-2 bg-white text-gray-900"
        rows={2}
      />

      <div className="flex gap-2">
        <button
          onClick={handleSubmit}
          className="text-xs bg-blue-600 text-white px-3 py-1 rounded hover:bg-blue-700"
        >
          Submit
        </button>
        <button
          onClick={() => setIsOpen(false)}
          className="text-xs text-gray-500 hover:text-gray-700"
        >
          Cancel
        </button>
      </div>
    </div>
  );
};
