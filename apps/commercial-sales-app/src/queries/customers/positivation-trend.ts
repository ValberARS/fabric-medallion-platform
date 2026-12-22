import type { ManagedQueryFactoryParams } from "@microsoft/fabric-interaction-manager";
import type { VisualizationSpec } from "@microsoft/fabric-visuals";
import { insertInteractionFilters } from "@/lib/query-factory";
import type { ColumnMetadataMap } from "@/lib/to-data-table";
import baseQuery from "./positivation-trend.dax?raw";
import spec from "./positivation-trend.json";

/** Layered combo target (filter only). */
export function positivationTrend({ interactionFilters = [] }: ManagedQueryFactoryParams = {}) {
    const columnMetadata: ColumnMetadataMap = {
        "Date[Year Month Number]": { name: "YearMonthNumber", displayName: "Year month number", format: "0" },
        "Date[Year Month]": { name: "YearMonth", displayName: "Month" },
        "[Positivation]": { name: "Positivation", displayName: "Positivation", format: "0.0%" },
        "[Customers]": { name: "Customers", displayName: "Active customers", format: "#,0" },
        "[New Customers]": { name: "NewCustomers", displayName: "New customers", format: "#,0" },
    };
    return {
        connection: "salesmodel",
        query: insertInteractionFilters(baseQuery, interactionFilters, "/*__FILTER_ARGUMENTS__*/", "beforeMeasures"),
        columnMetadata,
        vegaLiteSpec: spec as VisualizationSpec,
    };
}
