"use client";

import { FileText, ImageIcon, X } from "lucide-react";
import { useEffect, useState } from "react";

interface Props {
  file: File;
  onRemove: () => void;
  disabled?: boolean;
}

export default function AttachmentPreview({
  file,
  onRemove,
  disabled,
}: Props) {
  const isImage = file.type.startsWith("image/");
  const [preview, setPreview] = useState<string | null>(null);

  useEffect(() => {
    if (!isImage) return;

    const url = URL.createObjectURL(file);
    setPreview(url);

    return () => URL.revokeObjectURL(url);
  }, [file, isImage]);

  return (
    <div className="relative flex w-fit max-w-full items-center gap-3 rounded-xl border border-border bg-background p-3 pr-9">
      {isImage ? (
        preview ? (
          <img
            src={preview}
            alt={file.name}
            className="h-12 w-12 rounded-lg object-cover"
          />
        ) : (
          <ImageIcon size={32} />
        )
      ) : (
        <div className="rounded-lg bg-red-500/15 p-3">
          <FileText className="text-red-400" size={24} />
        </div>
      )}

      <div className="min-w-0">
        <p className="max-w-48 truncate text-sm font-medium">
          {file.name}
        </p>

        <p className="text-xs text-muted">
          {isImage ? "Image" : "PDF"} ·{" "}
          {(file.size / 1024 / 1024).toFixed(2)} MB
        </p>
      </div>

      <button
        type="button"
        disabled={disabled}
        onClick={onRemove}
        aria-label="Remove attachment"
        className="absolute right-2 top-2 rounded-full p-1 hover:bg-surface"
      >
        <X size={15} />
      </button>
    </div>
  );
}