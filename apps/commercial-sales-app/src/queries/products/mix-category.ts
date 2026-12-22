import type { ManagedQueryFactoryParams } from "@microsoft/fabric-interaction-manager";
import type { VisualizationSpec } from "@microsoft/fabric-visuals";
import { insertInteractionFilters } from "@/lib/query-factory";
import type { ColumnMetadataMap } from "@/lib/to-data-table";
import baseQuery from "./mix-category.dax?raw";
import spec from "./mix-category.json";

/** Mix chart target (filter only): shares are ratios, so no cross-highlight. */
export function mixCategory({ interactionFilters = [] }: ManagedQueryFactoryParams = {}) {
    const columnMetadata: ColumnMetadataMap = {
        "Product[Category]": { name: "Category", displayName: "Category" },
        "[Share]": { name: "Share", displayName: "Share", format: "0.0%" },
        "[Share PY]": { name: "SharePY", displayName: "Share PY", format: "0.0%" },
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
