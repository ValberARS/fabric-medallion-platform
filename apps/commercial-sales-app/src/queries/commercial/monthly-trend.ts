import type { ManagedQueryFactoryParams } from "@microsoft/fabric-interaction-manager";
import type { VisualizationSpec } from "@microsoft/fabric-visuals";
import { insertInteractionFilters } from "@/lib/query-factory";
import type { ColumnMetadataMap } from "@/lib/to-data-table";
import baseQuery from "./monthly-trend.dax?raw";
import spec from "./monthly-trend.json";

/** Line target (filter only): receives every selection, cannot cross-highlight. */
export function monthlyTrend({ interactionFilters = [] }: ManagedQueryFactoryParams = {}) {
    const columnMetadata: ColumnMetadataMap = {
        "Date[Year Month Number]": { name: "YearMonthNumber", displayName: "Year month number", format: "0" },
        "Date[Year Month]": { name: "YearMonth", displayName: "Month" },
        "[Net Sales]": { name: "NetSales", displayName: "Net sales", format: "$#,0" },
        "[Net Sales PY]": { name: "NetSalesPY", displayName: "Net sales PY", format: "$#,0" },
    };
    return {
        connection: "salesmodel",
        query: insertInteractionFilters(baseQuery, interactionFilters, "/*__FILTER_ARGUMENTS__*/", "beforeMeasures"),
        columnMetadata,
        vegaLiteSpec: spec as VisualizationSpec,
    };
}
