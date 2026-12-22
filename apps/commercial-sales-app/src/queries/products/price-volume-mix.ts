import type { ManagedQueryFactoryParams } from "@microsoft/fabric-interaction-manager";
import type { VisualizationSpec } from "@microsoft/fabric-visuals";
import { insertInteractionFilters } from "@/lib/query-factory";
import type { ColumnMetadataMap } from "@/lib/to-data-table";
import baseQuery from "./price-volume-mix.dax?raw";
import spec from "./price-volume-mix.json";

/** Price-volume-mix waterfall target (filter only). Two markers: the product base and the year count get the same filters. */
export function priceVolumeMix({ interactionFilters = [] }: ManagedQueryFactoryParams = {}) {
    const withProducts = insertInteractionFilters(baseQuery, interactionFilters, "/*__FILTER_ARGUMENTS__*/", "beforeMeasures");
    const columnMetadata: ColumnMetadataMap = {
        "[Order]": { name: "Order", displayName: "Order", format: "0" },
        "[Step]": { name: "Step", displayName: "Step" },
        "[Kind]": { name: "Kind", displayName: "Kind" },
        "[Value]": { name: "Value", displayName: "Value", format: "$#,0" },
        "[Years]": { name: "Years", displayName: "Years selected", format: "0" },
    };
    return {
        connection: "salesmodel",
        query: insertInteractionFilters(withProducts, interactionFilters, "/*__FILTER_ARGUMENTS_YEARS__*/", "beforeMeasures"),
        columnMetadata,
        vegaLiteSpec: spec as VisualizationSpec,
    };
}
