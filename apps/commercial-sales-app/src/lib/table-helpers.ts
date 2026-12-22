import type { DataTable } from "@microsoft/fabric-visuals-core";

/** Value of a named column in the first row (measures-only queries). */
export function cell(table: DataTable, name: string): { value: number | null; format?: string } {
    const index = table.columns.findIndex((c) => c.name === name);
    const value = table.rows[0]?.[index];
    return { value: typeof value === "number" ? value : null, format: table.columns[index]?.format };
}

/** Rows of a DataTable as objects keyed by column name. */
export function records(table: DataTable): Record<string, unknown>[] {
    return table.rows.map((row) => Object.fromEntries(table.columns.map((c, i) => [c.name, row[i]])));
}

export const fmt = {
    money: (v: number) => new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", notation: "compact", maximumFractionDigits: 1 }).format(v),
    pct: (v: number) => new Intl.NumberFormat("en-US", { style: "percent", maximumFractionDigits: 1 }).format(v),
    signedPct: (v: number) => new Intl.NumberFormat("en-US", { style: "percent", maximumFractionDigits: 1, signDisplay: "always" }).format(v),
    points: (v: number) => `${v >= 0 ? "+" : "−"}${Math.abs(v * 100).toFixed(1)} pp`,
    int: (v: number) => new Intl.NumberFormat("en-US").format(v),
    signedMoney: (v: number) => `${v >= 0 ? "+" : "−"}${fmt.money(Math.abs(v))}`,
};
