import { useManagedInteractionSource } from "@microsoft/fabric-interaction-manager/react";
import { KpiCard, VegaVisual } from "@microsoft/fabric-visuals";
import { DataGrid } from "@microsoft/fabric-datagrid";
import { useThemeContext } from "@/hooks/theme.context";
import { useQueryFactoryTarget } from "@/hooks/use-query-factory-target";
import { Insights } from "@/components/insights";
import { TargetFrame } from "@/components/target-frame";
import { cell } from "@/lib/table-helpers";
import { category, categoryAlignment, kpis, monthlyTrend, territoryGroup, territoryGroupAlignment, topProducts } from "@/queries";

export function OverviewPage() {
    return (
        <>
            <Kpis />
            <Insights />
            <div className="grid grid-cols-1 gap-(--grid-gap) lg:grid-cols-12">
                <div className="lg:col-span-8"><Trend /></div>
                <div className="lg:col-span-4"><Territory /></div>
            </div>
            <div className="grid grid-cols-1 gap-(--grid-gap) lg:grid-cols-12">
                <div className="lg:col-span-5"><Category /></div>
                <div className="lg:col-span-7"><Products /></div>
            </div>
        </>
    );
}

function Kpis() {
    const { theme } = useThemeContext();
    const result = useQueryFactoryTarget("kpis", kpis, {});
    const table = "data" in result ? result.data : undefined;
    const change = table ? cell(table, "NetSalesChange") : { value: null };
    const tiles: [string, string, string][] = [
        ["Orders", "Orders", "Distinct sales orders"],
        ["AverageOrderValue", "Average order", "Net sales per order"],
        ["MarginPct", "Margin", "Net sales minus standard cost"],
        ["OnlinePct", "Online share", "Orders with no sales person"],
    ];
    return (
        <TargetFrame status={result.status} error={"error" in result ? result.error : undefined} title="KPIs">
            {table && (
                <div className="grid grid-cols-1 gap-(--grid-gap) sm:grid-cols-2 lg:grid-cols-5">
                    <KpiCard
                        header={{ title: "Net sales", subtitle: change.value === null ? "Select one year to compare with the previous year" : "vs the same months of the previous year" }}
                        theme={theme}
                        callout={{
                            metric: cell(table, "NetSales"),
                            ...(change.value === null ? {} : {
                                change: {
                                    value: change.value,
                                    format: "+0.0%;-0.0%;0.0%",
                                    icon: change.value >= 0 ? "▲" : "▼",
                                    color: change.value >= 0 ? "var(--color-success)" : "var(--color-destructive)",
                                },
                            }),
                        }}
                    />
                    {tiles.map(([name, title, subtitle]) => (
                        <KpiCard key={name} header={{ title, subtitle }} theme={theme} callout={{ metric: cell(table, name) }} />
                    ))}
                </div>
            )}
        </TargetFrame>
    );
}

function Trend() {
    const { theme } = useThemeContext();
    const result = useQueryFactoryTarget("trend", monthlyTrend, {});
    return (
        <TargetFrame status={result.status} error={"error" in result ? result.error : undefined} title="Monthly trend">
            {"data" in result && (
                <VegaVisual spec={monthlyTrend().vegaLiteSpec} data={result.data} theme={theme} style={{ height: 380 }}
                    header={{ title: "Net sales by month", subtitle: "Actual vs the same month of the previous year" }} />
            )}
        </TargetFrame>
    );
}

function Territory() {
    const { theme } = useThemeContext();
    const source = useManagedInteractionSource("territory");
    const result = useQueryFactoryTarget("territory", territoryGroup, {}, territoryGroupAlignment);
    return (
        <TargetFrame status={result.status} error={"error" in result ? result.error : undefined} title="Territory groups">
            {"data" in result && (
                <VegaVisual spec={territoryGroup().vegaLiteSpec} data={result.data} theme={theme} style={{ height: 380 }}
                    isCrossHighlightActive={result.isCrossHighlightActive}
                    selections={source.selections} selectableFields={source.selectableFields} onInteraction={source.onInteraction}
                    header={{ title: "Where sales come from", subtitle: "Net sales by territory group · click to filter" }} />
            )}
            {source.error && <p role="alert" className="text-200 text-destructive">{source.error.message}</p>}
        </TargetFrame>
    );
}

function Category() {
    const { theme } = useThemeContext();
    const source = useManagedInteractionSource("category");
    const result = useQueryFactoryTarget("category", category, {}, categoryAlignment);
    return (
        <TargetFrame status={result.status} error={"error" in result ? result.error : undefined} title="Categories">
            {"data" in result && (
                <VegaVisual spec={category().vegaLiteSpec} data={result.data} theme={theme} style={{ height: 420 }}
                    isCrossHighlightActive={result.isCrossHighlightActive}
                    selections={source.selections} selectableFields={source.selectableFields} onInteraction={source.onInteraction}
                    header={{ title: "Product categories", subtitle: "Net sales (margin in the tooltip) · click to filter" }} />
            )}
            {source.error && <p role="alert" className="text-200 text-destructive">{source.error.message}</p>}
        </TargetFrame>
    );
}

function Products() {
    const { theme } = useThemeContext();
    const result = useQueryFactoryTarget("products", topProducts, {});
    return (
        <TargetFrame status={result.status} error={"error" in result ? result.error : undefined} title="Top products">
            {"data" in result && (
                <div className="h-[420px]">
                    <DataGrid data={result.data} theme={theme}
                        header={{ title: "Top 20 products", subtitle: "Ranked by net sales within the current selection" }} />
                </div>
            )}
        </TargetFrame>
    );
}
