import Head from "next/head";
import { useEffect, useMemo, useState } from "react";

import DiffViewer from "../components/DiffViewer";
import FileUploader from "../components/FileUploader";
import ResultsTable from "../components/ResultsTable";
import {
  AnalysisResponse,
  compareDocuments,
  getAnalysis,
  UploadResponse
} from "../lib/api";

export default function HomePage() {
  const [oldDocument, setOldDocument] = useState<UploadResponse | null>(null);
  const [newDocument, setNewDocument] = useState<UploadResponse | null>(null);
  const [analysis, setAnalysis] = useState<AnalysisResponse | null>(null);
  const [analysisId, setAnalysisId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    if (!analysisId) {
      return;
    }

    let isCancelled = false;
    const interval = window.setInterval(async () => {
      try {
        const nextAnalysis = await getAnalysis(analysisId);
        if (!isCancelled) {
          setAnalysis(nextAnalysis);
          if (nextAnalysis.status === "completed" || nextAnalysis.status === "failed") {
            window.clearInterval(interval);
          }
        }
      } catch (pollError) {
        if (!isCancelled) {
          setError(pollError instanceof Error ? pollError.message : "Не удалось получить статус анализа.");
          window.clearInterval(interval);
        }
      }
    }, 2000);

    getAnalysis(analysisId)
      .then((nextAnalysis) => {
        if (!isCancelled) {
          setAnalysis(nextAnalysis);
          if (nextAnalysis.status === "completed" || nextAnalysis.status === "failed") {
            window.clearInterval(interval);
          }
        }
      })
      .catch((pollError) => {
        if (!isCancelled) {
          setError(pollError instanceof Error ? pollError.message : "Не удалось получить статус анализа.");
          window.clearInterval(interval);
        }
      });

    return () => {
      isCancelled = true;
      window.clearInterval(interval);
    };
  }, [analysisId]);

  const isBusy = isSubmitting || analysis?.status === "queued" || analysis?.status === "processing";
  const canCompare = Boolean(oldDocument && newDocument && !isBusy);

  const stats = useMemo(() => {
    const changes = analysis?.changes ?? [];
    return changes.reduce(
      (accumulator, change) => {
        accumulator.total += 1;
        accumulator[change.risk] += 1;
        return accumulator;
      },
      { total: 0, green: 0, yellow: 0, red: 0 }
    );
  }, [analysis?.changes]);

  const handleCompare = async () => {
    if (!oldDocument || !newDocument) {
      return;
    }

    setIsSubmitting(true);
    setError(null);
    setAnalysis(null);

    try {
      const response = await compareDocuments(oldDocument.document_id, newDocument.document_id);
      setAnalysisId(response.analysis_id);
    } catch (compareError) {
      setError(compareError instanceof Error ? compareError.message : "Не удалось запустить сравнение.");
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <>
      <Head>
        <title>NPA Compare Assistant</title>
        <meta
          name="description"
          content="MVP AI-ассистента для сравнения редакций нормативных правовых актов."
        />
      </Head>

      <main className="min-h-screen bg-[radial-gradient(circle_at_top_left,_rgba(15,118,110,0.18),_transparent_28%),radial-gradient(circle_at_top_right,_rgba(227,160,8,0.16),_transparent_24%),linear-gradient(180deg,_#f5efe1_0%,_#efe6d5_100%)] px-4 py-10 text-[#1d2b24] md:px-8">
        <section className="mx-auto max-w-7xl">
          <div className="grid gap-10 xl:grid-cols-[1.1fr_0.9fr]">
            <div className="rounded-[36px] border border-white/70 bg-[rgba(255,252,246,0.76)] p-8 shadow-soft backdrop-blur md:p-10">
              <p className="text-xs uppercase tracking-[0.32em] text-[#6f7c72]">AI legal workflow</p>
              <h1 className="mt-4 max-w-3xl font-display text-5xl leading-tight text-[#18261f] md:text-6xl">
                Сравнение редакций НПА с оценкой противоречий и юридического риска
              </h1>
              <p className="mt-6 max-w-2xl text-base leading-8 text-[#4b584e]">
                Загрузите старую и новую редакции документа. Система найдёт изменения, сопоставит их с
                релевантными статьями закона и покажет риск по каждому фрагменту.
              </p>

              <div className="mt-8 grid gap-4 sm:grid-cols-3">
                <StatCard label="Изменений" value={String(stats.total)} tone="neutral" />
                <StatCard label="Высокий риск" value={String(stats.red)} tone="red" />
                <StatCard label="Нужна проверка" value={String(stats.yellow)} tone="yellow" />
              </div>

              <div className="mt-8 rounded-[28px] border border-[#d9ddcf] bg-[#fffaf1] p-5">
                <p className="text-xs uppercase tracking-[0.28em] text-[#7c8579]">Текущий статус</p>
                <p className="mt-3 text-lg font-semibold text-[#1c2a23]">
                  {analysis
                    ? statusLabel(analysis.status, analysis.metadata.stage)
                    : "Ожидаем загрузку двух документов"}
                </p>
                {analysisId ? (
                  <p className="mt-2 text-sm text-[#546056]">Analysis ID: {analysisId}</p>
                ) : null}
                {error ? <p className="mt-3 text-sm text-[#b42318]">{error}</p> : null}
              </div>
            </div>

            <div className="space-y-5">
              <FileUploader
                label="Старая редакция"
                description="Загрузите исходную редакцию НПА для сравнения."
                uploaded={oldDocument}
                onUploaded={setOldDocument}
                disabled={isBusy}
              />
              <FileUploader
                label="Новая редакция"
                description="Загрузите обновлённую редакцию, чтобы запустить анализ изменений."
                uploaded={newDocument}
                onUploaded={setNewDocument}
                disabled={isBusy}
              />
              <button
                type="button"
                onClick={handleCompare}
                disabled={!canCompare}
                className="w-full rounded-[28px] bg-[#1f2937] px-6 py-4 text-base font-semibold text-[#f8f6f0] transition hover:bg-[#141b25] disabled:cursor-not-allowed disabled:bg-[#8b929d]"
              >
                {isBusy ? "Анализ выполняется..." : "Сравнить редакции"}
              </button>
            </div>
          </div>

          <section className="mt-10 space-y-10">
            {!analysis ? (
              <div className="rounded-[30px] border border-dashed border-[#c3cbbe] bg-white/70 p-8">
                <p className="text-xs uppercase tracking-[0.28em] text-[#7a867d]">Старт</p>
                <p className="mt-3 font-display text-3xl text-[#1a2922]">Загрузите две редакции документа</p>
                <p className="mt-3 max-w-2xl text-sm leading-7 text-[#4c584d]">
                  После загрузки система создаст diff по пунктам, найдёт релевантные статьи закона и покажет
                  уровень риска по каждому изменению.
                </p>
              </div>
            ) : analysis.status !== "completed" && analysis.status !== "failed" ? (
              <div className="rounded-[30px] border border-white/80 bg-[rgba(255,253,248,0.9)] p-8 shadow-soft">
                <p className="text-xs uppercase tracking-[0.28em] text-[#7a867d]">Обработка</p>
                <p className="mt-3 font-display text-3xl text-[#1a2922]">Идёт анализ документа</p>
                <p className="mt-3 max-w-2xl text-sm leading-7 text-[#4c584d]">
                  Backend уже строит diff, ищет релевантные статьи закона и формирует AI-объяснения.
                </p>
              </div>
            ) : analysis.status === "failed" ? (
              <div className="rounded-[30px] border border-[#f4b6ae] bg-[#fff1ef] p-8">
                <p className="text-xs uppercase tracking-[0.28em] text-[#a3564b]">Ошибка</p>
                <p className="mt-3 font-display text-3xl text-[#7c221a]">Анализ не завершился</p>
                <p className="mt-3 max-w-2xl text-sm leading-7 text-[#7b3a33]">
                  {analysis.error ?? "Проверьте формат документов и настройки backend."}
                </p>
              </div>
            ) : (
              <DiffViewer changes={analysis?.changes ?? []} />
            )}
            {analysis?.changes && analysis.changes.length > 0 ? <ResultsTable changes={analysis.changes} /> : null}
          </section>
        </section>
      </main>
    </>
  );
}

function StatCard({
  label,
  value,
  tone
}: {
  label: string;
  value: string;
  tone: "neutral" | "yellow" | "red";
}) {
  const tones = {
    neutral: "bg-[#eff7f0] text-[#184535]",
    yellow: "bg-[#fff3ce] text-[#876000]",
    red: "bg-[#ffe0da] text-[#9d1d15]"
  };

  return (
    <div className={`rounded-[24px] p-5 ${tones[tone]}`}>
      <p className="text-xs uppercase tracking-[0.24em] opacity-75">{label}</p>
      <p className="mt-3 text-3xl font-semibold">{value}</p>
    </div>
  );
}

function statusLabel(status: AnalysisResponse["status"], stage?: string | number) {
  if (status === "queued") {
    return "Задача поставлена в очередь";
  }
  if (status === "processing") {
    return `Идёт анализ: ${String(stage ?? "обработка")}`;
  }
  if (status === "completed") {
    return "Анализ завершён";
  }
  if (status === "failed") {
    return "Анализ завершился с ошибкой";
  }
  return status;
}
