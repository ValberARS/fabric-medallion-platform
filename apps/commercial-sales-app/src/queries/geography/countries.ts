import type { ManagedQueryFactoryParams } from "@microsoft/fabric-interaction-manager";
import type { VisualizationSpec } from "@microsoft/fabric-visuals";
import type { HighlightAlignment } from "@/hooks/use-query-factory-target";
import { insertInteractionFilters } from "@/lib/query-factory";
import type { ColumnMetadataMap } from "@/lib/to-data-table";
import baseQuery from "./countries.dax?raw";
import spec from "./countries.json";

/** Country bar: source (Country) and cross-highlight target; also feeds the country insights. */
export function countries({ interactionFilters = [] }: ManagedQueryFactoryParams = {}) {
    const columnMetadata: ColumnMetadataMap = {
        "Geography[Country]": { name: "Country", displayName: "Country" },
        "[Net Sales]": { name: "NetSales", displayName: "Net sales", format: "$#,0" },
        "[Delta Pct]": { name: "DeltaPct", displayName: "vs previous year", format: "+0.0%;-0.0%;0.0%" },
        "[Customers]": { name: "Customers", displayName: "Customers", format: "#,0" },
        "[Positivation]": { name: "Positivation", displayName: "Positivation", format: "0.0%" },
    };
    return {
        connection: "salesmodel",
        query: insertInteractionFilters(baseQuery, interactionFilters, "/*__FILTER_ARGUMENTS__*/", "beforeMeasures"),
        columnMetadata,
        vegaLiteSpec: spec as VisualizationSpec,
    };
}

export const countriesAlignment: HighlightAlignment = {
    groupingFields: ["Country"],
    missingMeasureReplacementValues: { NetSales: 0, DeltaPct: null, Customers: 0, Positivation: null },
    plottedMeasureFields: ["NetSales"],
};
