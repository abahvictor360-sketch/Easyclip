"use client";

import { useEffect, useState } from "react";
import { useTranslations } from "next-intl";
import { toast } from "sonner";
import { Check, Copy, Loader2, RefreshCw, Sparkles } from "lucide-react";
import { Button } from "@/components/ui/button";
import { requestAction } from "@/lib/clip-actions";

type PostCopy = { caption: string; keywords: string[]; hashtags: string[] };

function CopyButton({ text, label }: { text: string; label: string }) {
  const [copied, setCopied] = useState(false);
  return (
    <Button
      type="button"
      variant="ghost"
      size="sm"
      className="h-7 gap-1 px-2 text-xs"
      aria-label={label}
      onClick={async () => {
        await navigator.clipboard.writeText(text);
        setCopied(true);
        setTimeout(() => setCopied(false), 1500);
      }}
    >
      {copied ? <Check className="size-3.5" /> : <Copy className="size-3.5" />}
      {label}
    </Button>
  );
}

/** Caption, keywords and hashtags for posting one clip, written by the AI on request. */
export function PostCopyPanel({ taskId, clipId }: { taskId: string; clipId: string }) {
  const t = useTranslations("task.postCopy");
  const [copy, setCopy] = useState<PostCopy | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => setCopy(null), [clipId]);

  const generate = async (refresh: boolean) => {
    setLoading(true);
    try {
      const response = await requestAction(`/api/tasks/${taskId}/clips/${clipId}/post-copy`, "POST", { refresh });
      const data = await response.json();
      setCopy(data.post_copy);
    } catch (error) {
      toast.error(error instanceof Error ? error.message : t("error"));
    } finally {
      setLoading(false);
    }
  };

  if (!copy) {
    return (
      <Button type="button" variant="outline" className="w-full gap-2" disabled={loading} onClick={() => generate(false)}>
        {loading ? <Loader2 className="size-4 animate-spin" /> : <Sparkles className="size-4" />}
        {loading ? t("writing") : t("generate")}
      </Button>
    );
  }

  const hashtags = copy.hashtags.map((tag) => `#${tag}`).join(" ");
  const keywords = copy.keywords.join(", ");
  const fullPost = [copy.caption, hashtags].filter(Boolean).join("\n\n");

  return (
    <div className="space-y-3 rounded-xl border p-3 text-sm">
      <div className="flex items-center justify-between">
        <p className="font-medium">{t("title")}</p>
        <div className="flex">
          <CopyButton text={fullPost} label={t("copyAll")} />
          <Button type="button" variant="ghost" size="sm" className="h-7 gap-1 px-2 text-xs" disabled={loading} onClick={() => generate(true)}>
            {loading ? <Loader2 className="size-3.5 animate-spin" /> : <RefreshCw className="size-3.5" />}
            {t("rewrite")}
          </Button>
        </div>
      </div>
      <section className="space-y-1">
        <div className="flex items-center justify-between">
          <p className="text-xs font-medium text-muted-foreground">{t("caption")}</p>
          <CopyButton text={copy.caption} label={t("copy")} />
        </div>
        <p className="whitespace-pre-line">{copy.caption}</p>
      </section>
      {copy.hashtags.length > 0 && (
        <section className="space-y-1">
          <div className="flex items-center justify-between">
            <p className="text-xs font-medium text-muted-foreground">{t("hashtags")}</p>
            <CopyButton text={hashtags} label={t("copy")} />
          </div>
          <p className="text-sky-600 dark:text-sky-400">{hashtags}</p>
        </section>
      )}
      {copy.keywords.length > 0 && (
        <section className="space-y-1">
          <div className="flex items-center justify-between">
            <p className="text-xs font-medium text-muted-foreground">{t("keywords")}</p>
            <CopyButton text={keywords} label={t("copy")} />
          </div>
          <p className="text-muted-foreground">{keywords}</p>
          <p className="text-[11px] text-muted-foreground">{t("keywordsHint")}</p>
        </section>
      )}
    </div>
  );
}
