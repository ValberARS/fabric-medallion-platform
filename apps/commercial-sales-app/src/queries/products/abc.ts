import type { ManagedQueryFactoryParams } from "@microsoft/fabric-interaction-manager";
import type { VisualizationSpec } from "@microsoft/fabric-visuals";
import type { DataTable } from "@microsoft/fabric-visuals-core";
import { insertInteractionFilters } from "@/lib/query-factory";
import type { ColumnMetadataMap } from "@/lib/to-data-table";
import baseQuery from "./abc.dax?raw";
import spec from "./abc.json";

/** ABC curve target (filter only): the classes are recalculated in DAX for every selection. */
export function abc({ interactionFilters = [] }: ManagedQueryFactoryParams = {}) {
    const columnMetadata: ColumnMetadataMap = {
        "Product[Product]": { name: "Product", displayName: "Product" },
        "Product[Category]": { name: "Category", displayName: "Category" },
        "[Net Sales]": { name: "NetSales", displayName: "Net sales", format: "$#,0" },
        "[Rank]": { name: "Rank", displayName: "Rank", format: "0" },
        "[Share]": { name: "Share", displayName: "Share", format: "0.00%" },
        "[Cumulative Share]": { name: "CumulativeShare", displayName: "Cumulative share", format: "0.0%" },
        "[Class]": { name: "Class", displayName: "Class" },
    };
    return {
        connection: "salesmodel",
        query: insertInteractionFilters(baseQuery, interactionFilters, "/*__FILTER_ARGUMENTS__*/", "beforeMeasures"),
        columnMetadata,
        vegaLiteSpec: spec as VisualizationSpec,
    };
}

/** Class summary shaped in TypeScript from the validated ABC rows (presentation, no new calculation). */
export function abcSummary(table: DataTable): DataTable {
    const col = (name: string) => table.columns.findIndex((c) => c.name === name);
    const [classIndex, salesIndex] = [col("Class"), col("NetSales")];
    const total = table.rows.reduce((sum, row) => sum + (Number(row[salesIndex]) || 0), 0);
    const rows = ["A", "B", "C"].map((cls) => {
        const members = table.rows.filter((row) => row[classIndex] === cls);
        const sales = members.reduce((sum, row) => sum + (Number(row[salesIndex]) || 0), 0);
        return [cls, members.length, members.length / Math.max(table.rows.length, 1), sales, total ? sales / total : null];
    });
    return {
        columns: [
            { name: "Class", displayName: "Class" },
            { name: "Products", displayName: "Products", format: "#,0" },
            { name: "ProductShare", displayName: "% of products", format: "0.0%" },
            { name: "NetSales", displayName: "Net sales", format: "$#,0" },
            { name: "SalesShare", displayName: "% of net sales", format: "0.0%" },
        ],
        rows,
    };
}
