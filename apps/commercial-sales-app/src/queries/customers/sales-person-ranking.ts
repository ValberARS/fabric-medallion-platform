import type { ManagedQueryFactoryParams } from "@microsoft/fabric-interaction-manager";
import { insertInteractionFilters } from "@/lib/query-factory";
import type { ColumnMetadataMap } from "@/lib/to-data-table";
import baseQuery from "./sales-person-ranking.dax?raw";

/** Sales person ranking grid (target-only). Rank movement is rendered by the grid from Rank and Rank PY. */
export function salesPersonRanking({ interactionFilters = [] }: ManagedQueryFactoryParams = {}) {
    const columnMetadata: ColumnMetadataMap = {
        "Sales Person[Sales Person]": { name: "SalesPerson", displayName: "Sales person" },
        "[Rank]": { name: "Rank", displayName: "Rank", format: "0" },
        "[Rank PY]": { name: "RankPY", displayName: "Rank PY", format: "0" },
        "[Net Sales]": { name: "NetSales", displayName: "Net sales", format: "$#,0" },
        "[Delta Pct]": { name: "DeltaPct", displayName: "vs PY", format: "+0.0%;-0.0%;0.0%" },
        "[Customers]": { name: "Customers", displayName: "Customers", format: "#,0" },
    };
    return {
        connection: "salesmodel",
        query: insertInteractionFilters(baseQuery, interactionFilters, "/*__FILTER_ARGUMENTS__*/", "beforeMeasures"),
        columnMetadata,
    };
}
