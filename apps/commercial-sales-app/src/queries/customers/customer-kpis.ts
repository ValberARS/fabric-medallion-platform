import type { ManagedQueryFactoryParams } from "@microsoft/fabric-interaction-manager";
import { insertInteractionFilters } from "@/lib/query-factory";
import type { ColumnMetadataMap } from "@/lib/to-data-table";
import baseQuery from "./customer-kpis.dax?raw";

/** Positivation KPIs (measures only, target-only). */
export function customerKpis({ interactionFilters = [] }: ManagedQueryFactoryParams = {}) {
    const columnMetadata: ColumnMetadataMap = {
        "[Customers]": { name: "Customers", displayName: "Active customers", format: "#,0" },
        "[Customer Base]": { name: "CustomerBase", displayName: "Customer base", format: "#,0" },
        "[Positivation]": { name: "Positivation", displayName: "Positivation", format: "0.0%" },
        "[New Customers]": { name: "NewCustomers", displayName: "New customers", format: "#,0" },
    };
    return {
        connection: "salesmodel",
        query: insertInteractionFilters(baseQuery, interactionFilters, "/*__FILTER_ARGUMENTS__*/", "afterTable"),
        columnMetadata,
    };
}
