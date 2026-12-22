import type { ManagedQueryFactoryParams } from "@microsoft/fabric-interaction-manager";
import type { VisualizationSpec } from "@microsoft/fabric-visuals";
import { insertInteractionFilters } from "@/lib/query-factory";
import type { ColumnMetadataMap } from "@/lib/to-data-table";
import baseQuery from "./positivation-territory.dax?raw";
import spec from "./positivation-territory.json";

/** Positivation is a ratio: filter-only target (no cross-highlight of non-additive values). */
export function positivationTerritory({ interactionFilters = [] }: ManagedQueryFactoryParams = {}) {
    const columnMetadata: ColumnMetadataMap = {
        "Territory[Territory]": { name: "Territory", displayName: "Territory" },
        "[Positivation]": { name: "Positivation", displayName: "Positivation", format: "0.0%" },
        "[Customers]": { name: "Customers", displayName: "Active customers", format: "#,0" },
        "[Customer Base]": { name: "CustomerBase", displayName: "Customer base", format: "#,0" },
    };
    return {
        connection: "salesmodel",
        query: insertInteractionFilters(baseQuery, interactionFilters, "/*__FILTER_ARGUMENTS__*/", "beforeMeasures"),
        columnMetadata,
        vegaLiteSpec: spec as VisualizationSpec,
    };
}
