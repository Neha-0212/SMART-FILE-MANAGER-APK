import React from "react";
import { useDropzone } from "react-dropzone";
import { Upload } from "lucide-react";

const ACCEPT = {
  "application/pdf": [".pdf"],
  "application/vnd.openxmlformats-officedocument.wordprocessingml.document": [".docx"],
  "text/plain": [".txt", ".md"],
};

export default function UploadDropzone({ onDrop }) {
  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: ACCEPT,
    multiple: true,
  });

  return (
    <div
      {...getRootProps({
        className: `border-2 border-dashed border-ink p-6 text-left cursor-pointer btn-invert ${
          isDragActive ? "bg-ink text-page" : "bg-surface"
        }`,
      })}
      data-testid="upload-dropzone"
    >
      <input {...getInputProps()} data-testid="upload-input" />
      <div className="flex items-start gap-3">
        <Upload size={22} strokeWidth={2.5} />
        <div>
          <div className="heading text-lg font-bold leading-tight">
            Drop · PDF · DOCX · TXT
          </div>
          <div className="mono text-[11px] mt-1 opacity-70">
            or click to browse · max 25MB per file
          </div>
        </div>
      </div>
    </div>
  );
}
