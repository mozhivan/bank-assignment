import { ClipboardPaste, Mic, Square, Upload } from "lucide-react";
import { Tabs } from "radix-ui";
import { useId, useRef, useState } from "react";
import { useTranslation } from "react-i18next";

import { useDictation } from "@/components/followup/useDictation";
import { Button } from "@/components/ui/button";
import { ApiError } from "@/lib/api";
import { useSamples, useUploadNotes } from "@/lib/followup";

const MAX_UPLOAD_BYTES = 800 * 1024; // FR-031

const tabClass =
  "inline-flex items-center gap-1.5 border-b-2 border-transparent px-3 py-1.5 text-sm max-md:min-h-10 text-muted-foreground data-[state=active]:border-primary data-[state=active]:text-primary";

/** Meeting Notes by pasting, uploading a .txt or .vtt transcript, or dictating (AS-4.1, FR-031).
 *  Every way ends in the same editable text, which is what gets submitted. */
export function NotesInput({ value, onChange }: { value: string; onChange: (notes: string) => void }) {
  const { t } = useTranslation();
  const notesId = useId();
  const samples = useSamples();
  const upload = useUploadNotes();
  const [loaded, setLoaded] = useState<string | null>(null);
  const [tooLarge, setTooLarge] = useState(false);
  const fileInput = useRef<HTMLInputElement>(null);
  const append = (text: string) => onChange(value.trim() ? `${value.trimEnd()}\n${text}` : text);
  const dictation = useDictation((text) => append(text));

  const pick = (file: File | undefined) => {
    setLoaded(null);
    setTooLarge(false);
    upload.reset();
    if (!file) return;
    if (file.size > MAX_UPLOAD_BYTES) return setTooLarge(true);
    upload.mutate(file, {
      onSuccess: (result) => {
        onChange(result.notes);
        setLoaded(result.filename);
      },
    });
    if (fileInput.current) fileInput.current.value = "";
  };

  const uploadError = tooLarge
    ? t("followup.upload.tooLarge")
    : upload.error instanceof ApiError
      ? t([`followup.upload.errors.${upload.error.code}`, "followup.upload.errors.default"])
      : upload.error
        ? t("followup.upload.errors.default")
        : null;

  return (
    <div className="space-y-2">
      <Tabs.Root defaultValue="paste">
        <Tabs.List aria-label={t("followup.notesMethod")} className="flex gap-1 border-b">
          <Tabs.Trigger value="paste" className={tabClass}>
            <ClipboardPaste className="size-4" aria-hidden="true" />
            {t("followup.tabs.paste")}
          </Tabs.Trigger>
          <Tabs.Trigger value="upload" className={tabClass}>
            <Upload className="size-4" aria-hidden="true" />
            {t("followup.tabs.upload")}
          </Tabs.Trigger>
          {dictation.supported && (
            <Tabs.Trigger value="dictate" className={tabClass}>
              <Mic className="size-4" aria-hidden="true" />
              {t("followup.tabs.dictate")}
            </Tabs.Trigger>
          )}
        </Tabs.List>

        <Tabs.Content value="paste" className="space-y-2 pt-3 text-sm">
          <p className="text-muted-foreground">{t("followup.pasteHint")}</p>
          {samples.data && (
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-muted-foreground">{t("followup.samples")}</span>
              {samples.data.samples.map((sample) => (
                <Button key={sample.id} type="button" variant="outline" size="xs" className="h-auto min-h-6 max-w-full shrink py-1 text-start whitespace-normal max-md:min-h-10" title={sample.title} translate="no" onClick={() => onChange(sample.notes)}>
                  <span dir="ltr">{sample.id}: {sample.profile}</span>
                </Button>
              ))}
            </div>
          )}
        </Tabs.Content>

        <Tabs.Content value="upload" className="space-y-2 pt-3 text-sm">
          <label className="block">
            <span className="text-muted-foreground">{t("followup.upload.hint")}</span>
            <input
              ref={fileInput}
              type="file"
              accept=".txt,.vtt,text/plain,text/vtt"
              className="mt-1 block text-sm file:me-3 file:rounded-md file:border file:bg-background file:px-3 file:py-1"
              onChange={(e) => pick(e.target.files?.[0])}
              aria-label={t("followup.upload.choose")}
            />
          </label>
          {upload.isPending && <p role="status">{t("followup.upload.reading")}</p>}
          {loaded && <p role="status">{t("followup.upload.loaded", { name: loaded })}</p>}
          {uploadError && <p role="alert" className="text-destructive">{uploadError}</p>}
        </Tabs.Content>

        {dictation.supported && (
          <Tabs.Content value="dictate" className="space-y-2 pt-3 text-sm">
            <p className="text-muted-foreground">{t("followup.dictateHint")}</p>
            {dictation.listening ? (
              <Button type="button" variant="destructive" size="sm" onClick={dictation.stop}>
                <Square aria-hidden="true" />
                {t("followup.stopDictation")}
              </Button>
            ) : (
              <Button type="button" variant="outline" size="sm" onClick={dictation.start}>
                <Mic aria-hidden="true" />
                {t("followup.startDictation")}
              </Button>
            )}
            {dictation.listening && <p role="status">{t("followup.listening")}</p>}
            {dictation.error && <p role="alert" className="text-destructive">{t("followup.dictationError", { error: dictation.error })}</p>}
          </Tabs.Content>
        )}
      </Tabs.Root>

      <label htmlFor={notesId} className="block text-sm font-medium">
        {t("followup.notes")}
      </label>
      <textarea
        id={notesId}
        dir="ltr"
        lang="en"
        rows={10}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="w-full rounded-md border bg-background p-2 text-sm"
      />
    </div>
  );
}
