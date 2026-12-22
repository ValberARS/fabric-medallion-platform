import type { ManagedQueryFactoryParams } from "@microsoft/fabric-interaction-manager";
import { insertInteractionFilters } from "@/lib/query-factory";
import type { ColumnMetadataMap } from "@/lib/to-data-table";
import baseQuery from "./kpis.dax?raw";

/** Headline KPIs (measures only). Target-only: it re-evaluates under every selection on the page. */
export const kpisColumnMetadata: ColumnMetadataMap = {
    "[Net Sales]": { name: "NetSales", displayName: "Net sales", format: "$#,0" },
    "[Net Sales Change]": { name: "NetSalesChange", displayName: "vs previous year", format: "+0.0%;-0.0%;0.0%" },
    "[Orders]": { name: "Orders", displayName: "Orders", format: "#,0" },
    "[Average Order Value]": { name: "AverageOrderValue", displayName: "Average order", format: "$#,0.00" },
    "[Margin Pct]": { name: "MarginPct", displayName: "Margin", format: "0.0%" },
    "[Online Pct]": { name: "OnlinePct", displayName: "Online share", format: "0.0%" },
};

export function kpis({ interactionFilters = [] }: ManagedQueryFactoryParams = {}) {
    return {
        connection: "salesmodel",
        query: insertInteractionFilters(baseQuery, interactionFilters, "/*__FILTER_ARGUMENTS__*/", "afterTable"),
        columnMetadata: kpisColumnMetadata,
    };
}
