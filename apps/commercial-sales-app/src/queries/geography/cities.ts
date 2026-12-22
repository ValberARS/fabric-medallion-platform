import type { ManagedQueryFactoryParams } from "@microsoft/fabric-interaction-manager";
import type { VisualizationSpec } from "@microsoft/fabric-visuals";
import world from "world-atlas/countries-110m.json";
import { insertInteractionFilters } from "@/lib/query-factory";
import type { ColumnMetadataMap } from "@/lib/to-data-table";
import baseQuery from "./cities.dax?raw";
import spec from "./cities.json";

/** Map target (filter only). The country outlines (world-atlas, ISC) are bundled with the app: no runtime download. */
const mapSpec = {
    ...spec,
    layer: [{ ...spec.layer[0], data: { ...spec.layer[0].data, values: world } }, spec.layer[1]],
} as unknown as VisualizationSpec;

export function cities({ interactionFilters = [] }: ManagedQueryFactoryParams = {}) {
    const columnMetadata: ColumnMetadataMap = {
        "Geography[City]": { name: "City", displayName: "City" },
        "Geography[State]": { name: "State", displayName: "State" },
        "Geography[Country]": { name: "Country", displayName: "Country" },
        "Geography[Latitude]": { name: "Latitude", displayName: "Latitude", format: "0.0000" },
        "Geography[Longitude]": { name: "Longitude", displayName: "Longitude", format: "0.0000" },
        "[Net Sales]": { name: "NetSales", displayName: "Net sales", format: "$#,0" },
        "[Customers]": { name: "Customers", displayName: "Customers", format: "#,0" },
    };
    return {
        connection: "salesmodel",
        query: insertInteractionFilters(baseQuery, interactionFilters, "/*__FILTER_ARGUMENTS__*/", "beforeMeasures"),
        columnMetadata,
        vegaLiteSpec: mapSpec,
    };
}
