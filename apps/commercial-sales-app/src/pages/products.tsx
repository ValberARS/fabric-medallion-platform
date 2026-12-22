import { useMemo } from "react";
import { VegaVisual } from "@microsoft/fabric-visuals";
import { DataGrid } from "@microsoft/fabric-datagrid";
import type { GridColumnDef } from "@microsoft/fabric-datagrid";
import type { DataTable } from "@microsoft/fabric-visuals-core";
import { useThemeContext } from "@/hooks/theme.context";
import { useQueryFactoryTarget } from "@/hooks/use-query-factory-target";
import { Note, TargetFrame } from "@/components/target-frame";
import { records } from "@/lib/table-helpers";
import { abc, abcSummary, mixCategory, mixSubcategory, priceVolumeMix } from "@/queries";

export function ProductsPage() {
    const { theme } = useThemeContext();
    const abcResult = useQueryFactoryTarget("abc", abc, {});
    const summary = useMemo(() => ("data" in abcResult ? abcSummary(abcResult.data) : undefined), [abcResult]);
    return (
        <>
            <div className="grid grid-cols-1 gap-(--grid-gap) lg:grid-cols-12">
                <div className="lg:col-span-8">
                    <TargetFrame status={abcResult.status} error={"error" in abcResult ? abcResult.error : undefined} title="ABC curve">
                        {"data" in abcResult && (
                            <VegaVisual spec={abc().vegaLiteSpec} data={abcResult.data} theme={theme} style={{ height: 380 }}
                                header={{ title: "ABC curve (Pareto)", subtitle: "Products ranked by net sales · class A until 80% of cumulative sales, B until 95%, C the rest" }} />
                        )}
                    </TargetFrame>
                </div>
                <div className="lg:col-span-4">
                    <TargetFrame status={abcResult.status} error={"error" in abcResult ? abcResult.error : undefined} title="ABC classes">
                        {summary && (
                            <div className="h-[380px]">
                                <DataGrid data={summary} theme={theme}
                                    header={{ title: "ABC classes", subtitle: "How concentrated the portfolio is in the selection" }} />
                            </div>
                        )}
                    </TargetFrame>
                </div>
            </div>
            <div className="grid grid-cols-1 gap-(--grid-gap) lg:grid-cols-12">
                <div className="lg:col-span-5"><Bridge /></div>
                <div className="lg:col-span-7"><MixChart /></div>
            </div>
            <MixGrid />
        </>
    );
}

function Bridge() {
    const { theme } = useThemeContext();
    const result = useQueryFactoryTarget("pvm", priceVolumeMix, {});
    const oneYear = "data" in result && records(result.data)[0]?.Years === 1;
    return (
        <TargetFrame status={result.status} error={"error" in result ? result.error : undefined} title="Price-volume-mix">
            {"data" in result && (oneYear ? (
                <VegaVisual spec={priceVolumeMix().vegaLiteSpec} data={result.data} theme={theme} style={{ height: 400 }}
                    header={{ title: "What moved net sales", subtitle: "Previous year → volume → mix → price → new and discontinued products → this year (exact, product by product)" }} />
            ) : <Note>Select one year to break the change against the previous year into volume, mix, price and product changes.</Note>)}
        </TargetFrame>
    );
}

function MixChart() {
    const { theme } = useThemeContext();
    const result = useQueryFactoryTarget("mixCategory", mixCategory, {});
    return (
        <TargetFrame status={result.status} error={"error" in result ? result.error : undefined} title="Mix">
            {"data" in result && (
                <VegaVisual spec={mixCategory().vegaLiteSpec} data={result.data} theme={theme} style={{ height: 400 }}
                    header={{ title: "Sales mix by category", subtitle: "Share of net sales this year vs the same months of the previous year (one year selected)" }} />
            )}
        </TargetFrame>
    );
}

/** Mix shift in percentage points: a presentation column computed from Share and Share PY. */
function withShift(table: DataTable): DataTable {
    const share = table.columns.findIndex((c) => c.name === "Share");
    const sharePY = table.columns.findIndex((c) => c.name === "SharePY");
    return {
        columns: [...table.columns, { name: "Shift", displayName: "Mix shift" }],
        rows: table.rows.map((row) => [...row,
            typeof row[share] === "number" && typeof row[sharePY] === "number" ? (row[share] as number) - (row[sharePY] as number) : null]),
    };
}

function MixGrid() {
    const { theme } = useThemeContext();
    const result = useQueryFactoryTarget("mixSubcategory", mixSubcategory, {});
    const table = useMemo(() => ("data" in result ? withShift(result.data) : undefined), [result]);
    const columns: GridColumnDef[] | undefined = table?.columns.map((c) => ({
        id: c.name, header: c.displayName ?? c.name,
        ...(c.name === "Shift" ? {
            cellRenderer: (value) => typeof value !== "number" ? <span className="text-muted-foreground">—</span>
                : <span className={value >= 0 ? "font-semibold text-success" : "font-semibold text-destructive"}>{value >= 0 ? "+" : "−"}{Math.abs(value * 100).toFixed(1)} pp</span>,
        } : {}),
    }));
    return (
        <TargetFrame status={result.status} error={"error" in result ? result.error : undefined} title="Subcategory mix">
            {table && columns && (
                <div className="h-[460px]">
                    <DataGrid data={table} columns={columns} theme={theme}
                        header={{ title: "Subcategory mix", subtitle: "Share of net sales, share in the previous year and the shift in percentage points" }} />
                </div>
            )}
        </TargetFrame>
    );
}
