import { ArrowUpRight, Layers, MapPin, Shuffle, Users } from "lucide-react";
import type { ReactNode } from "react";
import type { DataTable } from "@microsoft/fabric-visuals-core";
import { useQueryFactoryTarget } from "@/hooks/use-query-factory-target";
import { abc, countries, customerKpis, mixCategory, priceVolumeMix } from "@/queries";
import { cell, fmt, records } from "@/lib/table-helpers";

/**
 * Dynamic insights: short sentences written in the browser from validated query results (no new calculation),
 * re-evaluated for every selection. Each insight loads its own managed target and degrades on its own.
 */
export function Insights() {
    const countriesResult = useQueryFactoryTarget("insightCountries", countries, {});
    const pvmResult = useQueryFactoryTarget("insightPvm", priceVolumeMix, {});
    const abcResult = useQueryFactoryTarget("insightAbc", abc, {});
    const customersResult = useQueryFactoryTarget("insightCustomers", customerKpis, {});
    const mixResult = useQueryFactoryTarget("insightMix", mixCategory, {});
    const data = <T,>(r: { status: string } & Partial<{ data: T }>) => ("data" in r ? r.data : undefined);

    const items: { icon: ReactNode; title: string; text: string | null }[] = [
        { icon: <MapPin className="icon-size-200" aria-hidden />, title: "Geography", text: countryInsight(data<DataTable>(countriesResult)) },
        { icon: <Shuffle className="icon-size-200" aria-hidden />, title: "What moved sales", text: bridgeInsight(data<DataTable>(pvmResult)) },
        { icon: <Layers className="icon-size-200" aria-hidden />, title: "Concentration (ABC)", text: abcInsight(data<DataTable>(abcResult)) },
        { icon: <Users className="icon-size-200" aria-hidden />, title: "Customers", text: customerInsight(data<DataTable>(customersResult)) },
        { icon: <ArrowUpRight className="icon-size-200" aria-hidden />, title: "Mix shift", text: mixInsight(data<DataTable>(mixResult)) },
    ];
    return (
        <section aria-label="Dynamic insights" className="grid grid-cols-1 gap-(--grid-gap) md:grid-cols-2 xl:grid-cols-5">
            {items.map(({ icon, title, text }) => (
                <article key={title} className="flex flex-col gap-2 rounded-xl border border-border bg-card p-4 shadow-sm">
                    <header className="flex items-center gap-2 text-200 font-semibold uppercase tracking-wide text-brand-foreground">{icon}{title}</header>
                    {text === null
                        ? <div className="h-10 animate-pulse rounded-md bg-muted" aria-label={`Loading ${title}`} />
                        : <p className="text-300 leading-snug text-foreground">{text}</p>}
                </article>
            ))}
        </section>
    );
}

const ONE_YEAR = "Select one year to compare with the previous year.";

function countryInsight(table?: DataTable): string | null {
    if (!table) return null;
    const rows = records(table).filter((r) => typeof r.DeltaPct === "number");
    if (rows.length === 0) return ONE_YEAR;
    const sorted = [...rows].sort((a, b) => (b.DeltaPct as number) - (a.DeltaPct as number));
    const [best, worst] = [sorted[0], sorted[sorted.length - 1]];
    return `${best.Country} grows fastest (${fmt.signedPct(best.DeltaPct as number)}); ${worst.Country} is the slowest (${fmt.signedPct(worst.DeltaPct as number)}).`;
}

function bridgeInsight(table?: DataTable): string | null {
    if (!table) return null;
    const rows = records(table);
    if (rows[0]?.Years !== 1) return ONE_YEAR;
    const changes = rows.filter((r) => r.Kind === "change" && typeof r.Value === "number" && r.Value !== 0);
    if (changes.length === 0) return "No change against the previous year.";
    const sorted = [...changes].sort((a, b) => Math.abs(b.Value as number) - Math.abs(a.Value as number));
    const [first, second] = sorted;
    return `Largest effect: ${first.Step} (${fmt.signedMoney(first.Value as number)})` + (second ? `, then ${second.Step} (${fmt.signedMoney(second.Value as number)}).` : ".");
}

function abcInsight(table?: DataTable): string | null {
    if (!table) return null;
    const rows = records(table);
    const a = rows.filter((r) => r.Class === "A");
    if (rows.length === 0) return "No products sold in the selection.";
    const share = a.reduce((s, r) => s + ((r.Share as number) || 0), 0);
    return `${fmt.int(a.length)} products (${fmt.pct(a.length / rows.length)} of those sold) make ${fmt.pct(share)} of net sales: class A.`;
}

function customerInsight(table?: DataTable): string | null {
    if (!table) return null;
    const [active, base, positivation, newCustomers] = ["Customers", "CustomerBase", "Positivation", "NewCustomers"].map((n) => cell(table, n).value);
    if (active === null || base === null || positivation === null) return "No customers in the selection.";
    if (active === base) return `${fmt.int(active)} customers ordered. ${ONE_YEAR.replace("compare with the previous year", "measure positivation")}`;
    return `${fmt.pct(positivation)} positivation: ${fmt.int(active)} of ${fmt.int(base)} customers ordered, ${fmt.int(newCustomers ?? 0)} of them for the first time.`;
}

function mixInsight(table?: DataTable): string | null {
    if (!table) return null;
    const rows = records(table).filter((r) => typeof r.Share === "number" && typeof r.SharePY === "number");
    if (rows.length === 0) return ONE_YEAR;
    const shifts = rows.map((r) => ({ category: r.Category as string, shift: (r.Share as number) - (r.SharePY as number) }))
        .sort((a, b) => b.shift - a.shift);
    const [up, down] = [shifts[0], shifts[shifts.length - 1]];
    return `${up.category} gains ${fmt.points(up.shift)} of the mix; ${down.category} ${down.shift < 0 ? "loses" : "changes"} ${fmt.points(down.shift)}.`;
}
