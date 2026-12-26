"use client";

import { useRef, useState } from "react";
import { ArrowUp, Loader2, Plus } from "lucide-react";
import AttachmentPreview from "./AttachmentPreview";

interface Props {
  onSend: (message: string, file?: File) => Promise<void>;
  loading: boolean;
}

export default function ChatInput({
  onSend,
  loading,
}: Props) {
  const [input, setInput] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [error, setError] = useState("");
  const [dragging, setDragging] = useState(false);

  const fileInputRef = useRef<HTMLInputElement>(null);

  function selectFile(selected: File) {
    setError("");

    const isPDF =
      selected.name.toLowerCase().endsWith(".pdf");

    const isImage = [
      "image/jpeg",
      "image/png",
      "image/webp",
    ].includes(selected.type);

    if (!isPDF && !isImage) {
      setError("Only PDF, JPEG, PNG and WebP are supported.");
      return;
    }

    const maxSize =
      (isPDF ? 20 : 10) * 1024 * 1024;

    if (selected.size === 0) {
      setError("The selected file is empty.");
      return;
    }

    if (selected.size > maxSize) {
      setError(
        `Maximum file size is ${isPDF ? 20 : 10} MB.`
      );
      return;
    }

    setFile(selected);
  }

  async function handleSend() {
    if (loading || (!input.trim() && !file)) return;

    const message =
      input.trim() ||
      (file?.name.toLowerCase().endsWith(".pdf")
        ? "Summarize this document."
        : "Explain this image.");

    const selectedFile = file ?? undefined;

    setInput("");
    setFile(null);
    setError("");

    await onSend(message, selectedFile);
  }

  return (
    <div className="mx-auto w-full max-w-3xl px-4">
      <div
        onDragOver={(e) => {
          e.preventDefault();
          if (!loading) setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);

          if (loading) return;

          const droppedFile = e.dataTransfer.files[0];

          if (droppedFile) selectFile(droppedFile);
        }}
        className={`rounded-3xl border bg-surface p-3 transition-colors ${
          dragging
            ? "border-accent"
            : "border-border"
        }`}
      >
        {file && (
          <div className="mb-3">
            <AttachmentPreview
              file={file}
              onRemove={() => setFile(null)}
              disabled={loading}
            />
          </div>
        )}

        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask CortexAI anything..."
          rows={2}
          maxLength={5000}
          disabled={loading}
          className="max-h-48 w-full resize-none bg-transparent px-2 py-2 text-sm outline-none placeholder:text-muted"
          onKeyDown={(e) => {
            if (
              e.key === "Enter" &&
              !e.shiftKey &&
              !e.nativeEvent.isComposing
            ) {
              e.preventDefault();
              void handleSend();
            }
          }}
        />

        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,image/jpeg,image/png,image/webp"
              className="hidden"
              onChange={(e) => {
                const selected = e.target.files?.[0];

                if (selected) selectFile(selected);

                e.target.value = "";
              }}
            />

            <button
              type="button"
              title="Attach PDF or image"
              aria-label="Attach file"
              disabled={loading}
              onClick={() => fileInputRef.current?.click()}
              className="rounded-full p-2 hover:bg-background disabled:opacity-40"
            >
              <Plus size={22} />
            </button>

            {loading && (
              <span className="text-xs text-muted">
                Processing request...
              </span>
            )}
          </div>

          <button
            type="button"
            onClick={() => void handleSend()}
            disabled={
              loading || (!input.trim() && !file)
            }
            aria-label="Send message"
            className="flex h-9 w-9 items-center justify-center rounded-full bg-foreground text-background disabled:opacity-30"
          >
            {loading ? (
              <Loader2 size={18} className="animate-spin" />
            ) : (
              <ArrowUp size={20} />
            )}
          </button>
        </div>
      </div>

      {error && (
        <p className="mt-2 text-sm text-red-400">
          {error}
        </p>
      )}

      <p className="py-3 text-center text-xs text-muted">
        CortexAI can make mistakes. Verify important information.
      </p>
    </div>
  );
}