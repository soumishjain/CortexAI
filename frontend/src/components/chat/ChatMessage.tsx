"use client";

import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { BrainCircuit, Copy } from "lucide-react";
import { useState } from "react";
import type { Message } from "@/types/chat";

export default function ChatMessage({
  message,
}: {
  message: Message;
}) {
  const [copied, setCopied] = useState(false);

  if (message.role === "user") {
    return (
      <div className="flex justify-end">
        <div className="max-w-[85%] whitespace-pre-wrap break-words rounded-3xl bg-surface px-5 py-3 text-[15px]">
          {message.content}
        </div>
      </div>
    );
  }

  return (
    <div className="flex items-start gap-4">

      <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full border border-border">
        <BrainCircuit size={19} />
      </div>

      <div className="min-w-0 flex-1">

        <div className="markdown-content text-[15px] leading-7">
          <ReactMarkdown remarkPlugins={[remarkGfm]}>
            {message.content}
          </ReactMarkdown>
        </div>

        {message.sources && message.sources.length > 0 && (
          <div className="mt-4 rounded-xl border border-border p-3">
            <p className="mb-2 text-sm font-medium">
              Sources
            </p>

            {message.sources.map((source, index) => {
              const url = source.url;
              const safeUrl =
                typeof url === "string" &&
                /^https?:\/\//i.test(url);

              return (
                <div key={index} className="py-1 text-sm">
                  {safeUrl ? (
                    <a
                      href={url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="break-all text-blue-400 hover:underline"
                    >
                      {source.title || url}
                    </a>
                  ) : (
                    <span>
                      {source.title || `Source ${index + 1}`}
                    </span>
                  )}
                </div>
              );
            })}
          </div>
        )}

        <button
          onClick={async () => {
            try {
              await navigator.clipboard.writeText(
                message.content
              );
              setCopied(true);
              setTimeout(() => setCopied(false), 1500);
            } catch {
              setCopied(false);
            }
          }}
          className="mt-3 flex items-center gap-2 rounded-md p-2 text-xs text-muted hover:bg-surface"
        >
          <Copy size={15} />
          {copied ? "Copied" : "Copy"}
        </button>

      </div>
    </div>
  );
}