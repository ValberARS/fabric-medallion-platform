import { useMemo } from "react";
import { KpiCard, VegaVisual } from "@microsoft/fabric-visuals";
import { DataGrid } from "@microsoft/fabric-datagrid";
import type { GridColumnDef } from "@microsoft/fabric-datagrid";
import type { DataTable } from "@microsoft/fabric-visuals-core";
import { useThemeContext } from "@/hooks/theme.context";
import { useQueryFactoryTarget } from "@/hooks/use-query-factory-target";
import { TargetFrame } from "@/components/target-frame";
import { cell } from "@/lib/table-helpers";
import { customerKpis, positivationTerritory, positivationTrend, salesPersonRanking } from "@/queries";

export function CustomersPage() {
    const { theme } = useThemeContext();
    const kpiResult = useQueryFactoryTarget("custKpis", customerKpis, {});
    const trendResult = useQueryFactoryTarget("positivationTrend", positivationTrend, {});
    const territoryResult = useQueryFactoryTarget("positivationTerritory", positivationTerritory, {});
    const kpiTable = "data" in kpiResult ? kpiResult.data : undefined;
    const allYears = kpiTable ? cell(kpiTable, "Customers").value === cell(kpiTable, "CustomerBase").value : false;
    return (
        <>
            <TargetFrame status={kpiResult.status} error={"error" in kpiResult ? kpiResult.error : undefined} title="Customer KPIs">
                {kpiTable && (
                    <div className="grid grid-cols-1 gap-(--grid-gap) sm:grid-cols-2 lg:grid-cols-4">
                        <KpiCard theme={theme} header={{ title: "Positivation", subtitle: allYears ? "Select one year: over all years every customer is active" : "Share of the customer base that ordered" }}
                            callout={{ metric: cell(kpiTable, "Positivation") }} />
                        <KpiCard theme={theme} header={{ title: "Active customers", subtitle: "Ordered in the period" }} callout={{ metric: cell(kpiTable, "Customers") }} />
                        <KpiCard theme={theme} header={{ title: "Customer base", subtitle: "Ordered at least once up to the end of the period" }} callout={{ metric: cell(kpiTable, "CustomerBase") }} />
                        <KpiCard theme={theme} header={{ title: "New customers", subtitle: "First order ever in the period" }} callout={{ metric: cell(kpiTable, "NewCustomers") }} />
                    </div>
                )}
            </TargetFrame>
            <div className="grid grid-cols-1 gap-(--grid-gap) lg:grid-cols-12">
                <div className="lg:col-span-7">
                    <TargetFrame status={trendResult.status} error={"error" in trendResult ? trendResult.error : undefined} title="Positivation trend">
                        {"data" in trendResult && (
                            <VegaVisual spec={positivationTrend().vegaLiteSpec} data={trendResult.data} theme={theme} style={{ height: 380 }}
                                header={{ title: "Positivation by month", subtitle: "Line: share of the customer base that ordered · columns: active customers, new vs returning" }} />
                        )}
                    </TargetFrame>
                </div>
                <div className="lg:col-span-5">
                    <TargetFrame status={territoryResult.status} error={"error" in territoryResult ? territoryResult.error : undefined} title="Positivation by territory">
                        {"data" in territoryResult && (
                            <VegaVisual spec={positivationTerritory().vegaLiteSpec} data={territoryResult.data} theme={theme} style={{ height: 380 }}
                                header={{ title: "Positivation by territory", subtitle: "Which territories keep their customers buying" }} />
                        )}
                    </TargetFrame>
                </div>
            </div>
            <Ranking />
        </>
    );
}

/** Rank movement against the previous year: a presentation column computed from Rank and Rank PY. */
function withMovement(table: DataTable): DataTable {
    const rank = table.columns.findIndex((c) => c.name === "Rank");
    const rankPY = table.columns.findIndex((c) => c.name === "RankPY");
    return {
        columns: [...table.columns, { name: "Movement", displayName: "Movement" }],
        rows: table.rows.map((row) => [...row, typeof row[rankPY] === "number" ? (row[rankPY] as number) - (row[rank] as number) : null]),
    };
}

function Ranking() {
    const { theme } = useThemeContext();
    const result = useQueryFactoryTarget("ranking", salesPersonRanking, {});
    const table = useMemo(() => ("data" in result ? withMovement(result.data) : undefined), [result]);
    const columns: GridColumnDef[] | undefined = table?.columns.map((c) => ({
        id: c.name, header: c.displayName ?? c.name,
        ...(c.name === "Movement" ? {
            cellRenderer: (value) => typeof value !== "number" ? <span className="text-muted-foreground">new</span>
                : value === 0 ? <span className="text-muted-foreground">=</span>
                : <span className={value > 0 ? "font-semibold text-success" : "font-semibold text-destructive"}>{value > 0 ? "▲" : "▼"} {Math.abs(value)}</span>,
        } : {}),
        ...(c.name === "DeltaPct" ? {
            cellRenderer: (value) => typeof value !== "number" ? <span className="text-muted-foreground">—</span>
                : <span className={value >= 0 ? "text-success" : "text-destructive"}>{value >= 0 ? "+" : "−"}{Math.abs(value * 100).toFixed(1)}%</span>,
        } : {}),
    }));
    return (
        <TargetFrame status={result.status} error={"error" in result ? result.error : undefined} title="Sales person ranking">
            {table && columns && (
                <div className="h-[460px]">
                    <DataGrid data={table} columns={columns} theme={theme}
                        header={{ title: "Sales person ranking", subtitle: "Rank by net sales in the selection, movement against the previous year's rank (one year selected); online orders excluded" }} />
                </div>
            )}
        </TargetFrame>
    );
}
