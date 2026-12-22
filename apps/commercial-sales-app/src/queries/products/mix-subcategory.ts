import type { ManagedQueryFactoryParams } from "@microsoft/fabric-interaction-manager";
import { insertInteractionFilters } from "@/lib/query-factory";
import type { ColumnMetadataMap } from "@/lib/to-data-table";
import baseQuery from "./mix-subcategory.dax?raw";

/** Subcategory mix grid (target-only). The mix shift in points is added by the grid renderer from Share and Share PY. */
export function mixSubcategory({ interactionFilters = [] }: ManagedQueryFactoryParams = {}) {
    const columnMetadata: ColumnMetadataMap = {
        "Product[Category]": { name: "Category", displayName: "Category" },
        "Product[Subcategory]": { name: "Subcategory", displayName: "Subcategory" },
        "[Net Sales]": { name: "NetSales", displayName: "Net sales", format: "$#,0" },
        "[Share]": { name: "Share", displayName: "Share", format: "0.0%" },
        "[Share PY]": { name: "SharePY", displayName: "Share PY", format: "0.0%" },
        "[Margin Pct]": { name: "MarginPct", displayName: "Margin", format: "0.0%" },
    };
    return {
        connection: "salesmodel",
        query: insertInteractionFilters(baseQuery, interactionFilters, "/*__FILTER_ARGUMENTS__*/", "beforeMeasures"),
        columnMetadata,
    };
}
