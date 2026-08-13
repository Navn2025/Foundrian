import { useState } from "react";
import Button from "./ui/Button";
import { IconAlert } from "./icons";

export default function QuestionPanel({
  question,
  onSubmit,
  submitting,
  error,
}: {
  question: string;
  onSubmit: (answer: string) => void;
  submitting: boolean;
  error: string | null;
}) {
  const [value, setValue] = useState("");

  function submit() {
    if (!value.trim() || submitting) return;
    onSubmit(value.trim());
    setValue("");
  }

  return (
    <section
      aria-label="The pipeline needs your input"
      className="animate-rise relative overflow-hidden rounded-2xl border border-warn/45 bg-warn/10 p-5 shadow-lift ring-1 ring-warn/20 sm:p-6"
    >
      <span aria-hidden="true" className="absolute inset-x-0 top-0 h-0.5 bg-warn/60" />

      <div className="flex items-center gap-2 text-warn">
        <IconAlert className="h-3.5 w-3.5" />
        <span className="font-eyebrow text-[0.62rem]">Your co-founder needs an answer</span>
      </div>

      <p className="mt-3 font-secondary text-xl leading-snug font-semibold text-text sm:text-2xl">{question}</p>

      <div className="mt-4 flex flex-col gap-2.5 sm:flex-row sm:items-end">
        <label htmlFor="answer" className="sr-only">
          Your answer
        </label>
        <textarea
          id="answer"
          autoFocus
          rows={2}
          value={value}
          onChange={(e) => setValue(e.target.value)}
          onKeyDown={(e) => {
            if (e.key !== "Enter") return;
            // Enter sends (as it always has); Shift+Enter writes a newline.
            if (e.shiftKey && !e.metaKey && !e.ctrlKey) return;
            e.preventDefault();
            submit();
          }}
          placeholder="Type your answer…"
          className="min-w-0 flex-1 resize-none rounded-xl border border-border bg-surface px-4 py-3 text-sm text-text transition-colors placeholder:text-text-faint focus:border-warn focus:outline-none"
        />
        <Button variant="primary" size="md" onClick={submit} disabled={!value.trim()} loading={submitting}>
          {submitting ? "Sending" : "Send"}
        </Button>
      </div>

      <p className="mt-2 text-[0.7rem] text-text-faint">
        Enter to send · Shift + Enter for a new line — the run stays paused until you reply.
      </p>
      {error && <p className="mt-2 text-sm text-err">{error}</p>}
    </section>
  );
}
