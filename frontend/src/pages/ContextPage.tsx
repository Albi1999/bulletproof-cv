import { FileText, Sparkles, Upload } from "lucide-react";
import { useRef, useState } from "react";
import { Link } from "react-router-dom";

import { Button, Card, Page } from "../components/ui";
import { api, type ExtractReport } from "../lib/api";
import { useAction, useResource } from "../lib/hooks";

export function ContextPage() {
  const files = useResource(api.context);
  const [report, setReport] = useState<ExtractReport>();
  const input = useRef<HTMLInputElement>(null);
  const { busy, error, run } = useAction();

  const upload = (selected: File[]) =>
    run(async () => {
      for (const file of selected) await api.upload(file);
      await files.refresh();
    });

  return (
    <Page
      title="Documents"
      subtitle="Old CVs, project notes, READMEs, reviews. The model reads them and proposes facts, each with a quote."
      error={error ?? files.error}
      actions={
        <>
          <input
            ref={input}
            type="file"
            multiple
            hidden
            aria-label="Upload documents"
            onChange={(e) => {
              void upload([...(e.target.files ?? [])]);
              e.target.value = "";
            }}
          />
          <Button variant="ghost" disabled={busy} onClick={() => input.current?.click()}>
            <Upload className="size-4" aria-hidden /> Upload
          </Button>
          <Button
            disabled={busy || !files.data?.length}
            onClick={() => run(async () => setReport(await api.extract()))}
          >
            <Sparkles className="size-4" aria-hidden /> {busy ? "Working..." : "Find facts"}
          </Button>
        </>
      }
    >
      {report && (
        <Card title="Result">
          <p role="status" className="text-sm">
            {report.added.length} new facts proposed. <Link className="text-accent underline" to="/facts">Review them</Link>
          </p>
          {report.dropped.length > 0 && (
            <div className="mt-3 text-sm">
              <p className="font-medium">Dropped, because the quoted evidence is not in your documents:</p>
              <ul className="mt-1 list-disc pl-5 text-muted">
                {report.dropped.map((text) => <li key={text}>{text}</li>)}
              </ul>
            </div>
          )}
          {report.skipped.map((text) => <p key={text} className="mt-2 text-sm text-amber-900">{text}</p>)}
        </Card>
      )}
      <Card>
        {files.data?.length === 0 && (
          <p className="text-sm text-muted">No documents yet. PDF, Word, Markdown and plain text all work.</p>
        )}
        <ul aria-label="Documents" className="divide-y divide-line">
          {files.data?.map((file) => (
            <li key={file.name} className="flex items-center gap-3 py-2 text-sm">
              <FileText className="size-4 text-muted" aria-hidden />
              <span className="flex-1">{file.name}</span>
              <span className="text-muted">{Math.max(1, Math.round(file.size / 1024))} KB</span>
            </li>
          ))}
        </ul>
      </Card>
    </Page>
  );
}
