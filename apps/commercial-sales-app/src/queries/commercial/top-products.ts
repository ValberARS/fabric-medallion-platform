import type { ManagedQueryFactoryParams } from "@microsoft/fabric-interaction-manager";
import { insertInteractionFilters } from "@/lib/query-factory";
import type { ColumnMetadataMap } from "@/lib/to-data-table";
import baseQuery from "./top-products.dax?raw";

/** Top 20 products grid: target-only (filtered by every selection; the ranking reruns under the filters). */
export function topProducts({ interactionFilters = [] }: ManagedQueryFactoryParams = {}) {
    const columnMetadata: ColumnMetadataMap = {
        "Product[Product]": { name: "Product", displayName: "Product" },
        "Product[Category]": { name: "Category", displayName: "Category" },
        "[Net Sales]": { name: "NetSales", displayName: "Net sales", format: "$#,0" },
        "[Quantity]": { name: "Quantity", displayName: "Units", format: "#,0" },
        "[Margin Pct]": { name: "MarginPct", displayName: "Margin", format: "0.0%" },
    };
    return {
        connection: "salesmodel",
        query: insertInteractionFilters(baseQuery, interactionFilters, "/*__FILTER_ARGUMENTS__*/", "beforeMeasures"),
        columnMetadata,
    };
}
