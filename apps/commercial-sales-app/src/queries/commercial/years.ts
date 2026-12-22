import type { ColumnMetadataMap } from "@/lib/to-data-table";
import query from "./years.dax?raw";

/** Years with sales: the values of the year slicer. Not a target (it lists every year whatever is selected). */
export const yearsColumnMetadata: ColumnMetadataMap = {
    "Date[Year]": { name: "Year", displayName: "Year", format: "0" },
    "[Net Sales]": { name: "NetSales", displayName: "Net sales", format: "$#,0" },
};

export const years = { connection: "salesmodel", query, columnMetadata: yearsColumnMetadata };
