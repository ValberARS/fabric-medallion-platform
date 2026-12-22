import type { ManagedQueryFactoryParams } from "@microsoft/fabric-interaction-manager";
import type { VisualizationSpec } from "@microsoft/fabric-visuals";
import type { HighlightAlignment } from "@/hooks/use-query-factory-target";
import { insertInteractionFilters } from "@/lib/query-factory";
import type { ColumnMetadataMap } from "@/lib/to-data-table";
import baseQuery from "./territory-group.dax?raw";
import spec from "./territory-group.json";

/** Bar source and cross-highlight target. */
export function territoryGroup({ interactionFilters = [] }: ManagedQueryFactoryParams = {}) {
    const columnMetadata: ColumnMetadataMap = {
        "Territory[Territory Group]": { name: "TerritoryGroup", displayName: "Territory group" },
        "[Net Sales]": { name: "NetSales", displayName: "Net sales", format: "$#,0" },
    };
    return {
        connection: "salesmodel",
        query: insertInteractionFilters(baseQuery, interactionFilters, "/*__FILTER_ARGUMENTS__*/", "beforeMeasures"),
        columnMetadata,
        vegaLiteSpec: spec as VisualizationSpec,
    };
}

export const territoryGroupAlignment: HighlightAlignment = {
    groupingFields: ["TerritoryGroup"],
    missingMeasureReplacementValues: { NetSales: 0 },
    plottedMeasureFields: ["NetSales"],
};
