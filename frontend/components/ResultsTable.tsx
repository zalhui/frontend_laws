import { ChangeResult } from "../lib/api";

interface ResultsTableProps {
  changes: ChangeResult[];
}

const riskCellStyles: Record<string, string> = {
  green: "bg-[#d9f5e8] text-[#0f5f3d]",
  yellow: "bg-[#fff2c7] text-[#8a6100]",
  red: "bg-[#ffd9d5] text-[#9f1c14]"
};

export default function ResultsTable({ changes }: ResultsTableProps) {
  return (
    <div className="overflow-hidden rounded-[30px] border border-white/80 bg-[rgba(255,253,248,0.92)] shadow-soft">
      <div className="border-b border-[#ece7d8] px-6 py-5">
        <h2 className="font-display text-3xl text-[#1a2922]">Сводка по рискам</h2>
        <p className="mt-2 max-w-2xl text-sm leading-6 text-[#546056]">
          Таблица показывает уровень риска, объяснение AI и найденные нормы закона для каждого изменения.
        </p>
      </div>

      <div className="overflow-x-auto">
        <table className="min-w-full divide-y divide-[#ece7d8]">
          <thead className="bg-[#f5efe2]">
            <tr className="text-left text-xs uppercase tracking-[0.18em] text-[#6a746a]">
              <th className="px-6 py-4">Риск</th>
              <th className="px-6 py-4">Норма закона</th>
              <th className="px-6 py-4">Объяснение</th>
              <th className="px-6 py-4">Релевантные совпадения</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#f0eadc]">
            {changes.map((change, index) => (
              <tr key={`${change.risk}-${index}`} className="align-top">
                <td className="px-6 py-5">
                  <span className={`inline-flex rounded-full px-3 py-1 text-sm font-semibold ${riskCellStyles[change.risk]}`}>
                    {change.risk.toUpperCase()}
                  </span>
                </td>
                <td className="px-6 py-5 text-sm leading-6 text-[#1e2d25]">{change.law || "Не определено"}</td>
                <td className="px-6 py-5 text-sm leading-6 text-[#445146]">{change.explanation}</td>
                <td className="px-6 py-5 text-sm leading-6 text-[#445146]">
                  {change.law_matches.length === 0
                    ? "Совпадения не найдены"
                    : change.law_matches
                        .map(
                          (match) =>
                            `${match.law_name}, ${match.article} (score ${match.score.toFixed(2)})`
                        )
                        .join(" | ")}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

