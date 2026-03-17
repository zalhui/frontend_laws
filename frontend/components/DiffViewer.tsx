import { ChangeResult } from "../lib/api";

interface DiffViewerProps {
  changes: ChangeResult[];
}

const riskStyles: Record<string, string> = {
  green: "bg-[#d9f5e8] text-[#0f5f3d]",
  yellow: "bg-[#fff2c7] text-[#8a6100]",
  red: "bg-[#ffd9d5] text-[#9f1c14]"
};

function EmptyState() {
  return (
    <div className="rounded-[28px] border border-dashed border-[#c3cbbe] bg-white/70 p-8 text-center text-[#5d685e]">
      Изменений не обнаружено.
    </div>
  );
}

export default function DiffViewer({ changes }: DiffViewerProps) {
  if (changes.length === 0) {
    return <EmptyState />;
  }

  return (
    <div className="space-y-5">
      {changes.map((change, index) => (
        <article
          key={`${change.law}-${index}`}
          className="animate-float-in rounded-[30px] border border-white/80 bg-[rgba(255,253,248,0.9)] p-6 shadow-soft"
          style={{ animationDelay: `${index * 80}ms` }}
        >
          <div className="flex flex-col gap-4 md:flex-row md:items-start md:justify-between">
            <div>
              <p className="text-xs uppercase tracking-[0.28em] text-[#7a867d]">Изменение #{index + 1}</p>
              <h3 className="mt-2 font-display text-2xl text-[#1a2922]">{change.law || "Без явной привязки к статье"}</h3>
            </div>
            <span className={`inline-flex rounded-full px-3 py-1 text-sm font-semibold ${riskStyles[change.risk]}`}>
              {change.risk.toUpperCase()}
            </span>
          </div>

          <div className="mt-6 grid gap-4 lg:grid-cols-[1fr_60px_1fr]">
            <div className="rounded-3xl bg-[#fff1ef] p-5">
              <p className="text-xs uppercase tracking-[0.24em] text-[#a26056]">Было</p>
              <p className="mt-3 whitespace-pre-wrap text-sm leading-7 text-[#472a24]">
                {change.old || "Фрагмент отсутствовал в старой редакции."}
              </p>
            </div>

            <div className="hidden items-center justify-center lg:flex">
              <div className="flex h-12 w-12 items-center justify-center rounded-full bg-[#143d34] text-lg text-[#fcfaf5]">
                →
              </div>
            </div>

            <div className="rounded-3xl bg-[#e8f8ef] p-5">
              <p className="text-xs uppercase tracking-[0.24em] text-[#25724b]">Стало</p>
              <p className="mt-3 whitespace-pre-wrap text-sm leading-7 text-[#183123]">
                {change.new || "Фрагмент удалён в новой редакции."}
              </p>
            </div>
          </div>

          <div className="mt-5 flex flex-wrap items-center gap-3 text-sm text-[#4f5a51]">
            <span className="rounded-full bg-[#eef1e8] px-3 py-1">
              Семантическая близость: {change.similarity_score ?? "n/a"}
            </span>
            <span className="rounded-full bg-[#eef1e8] px-3 py-1">
              Конфликт: {change.conflict ? "да" : "нет"}
            </span>
          </div>
        </article>
      ))}
    </div>
  );
}

