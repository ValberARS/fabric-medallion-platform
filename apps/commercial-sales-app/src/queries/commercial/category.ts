import type { ManagedQueryFactoryParams } from "@microsoft/fabric-interaction-manager";
import type { VisualizationSpec } from "@microsoft/fabric-visuals";
import type { HighlightAlignment } from "@/hooks/use-query-factory-target";
import { insertInteractionFilters } from "@/lib/query-factory";
import type { ColumnMetadataMap } from "@/lib/to-data-table";
import baseQuery from "./category.dax?raw";
import spec from "./category.json";

/** Bar source and cross-highlight target. */
export function category({ interactionFilters = [] }: ManagedQueryFactoryParams = {}) {
    const columnMetadata: ColumnMetadataMap = {
        "Product[Category]": { name: "Category", displayName: "Category" },
        "[Net Sales]": { name: "NetSales", displayName: "Net sales", format: "$#,0" },
        "[Margin Pct]": { name: "MarginPct", displayName: "Margin", format: "0.0%" },
    };
    return {
        connection: "salesmodel",
        query: insertInteractionFilters(baseQuery, interactionFilters, "/*__FILTER_ARGUMENTS__*/", "beforeMeasures"),
        columnMetadata,
        vegaLiteSpec: spec as VisualizationSpec,
    };
}

export const categoryAlignment: HighlightAlignment = {
    groupingFields: ["Category"],
    // Margin is a ratio: a group missing from the highlighted subset keeps BLANK, not zero
    missingMeasureReplacementValues: { NetSales: 0, MarginPct: null },
    plottedMeasureFields: ["NetSales"],
};
