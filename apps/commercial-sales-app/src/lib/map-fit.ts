import type { VisualizationSpec } from "@microsoft/fabric-visuals";
import type { DataTable } from "@microsoft/fabric-visuals-core";

/** Longitude span (degrees) below which the map zooms to the points in the selection instead of showing the world. */
const ZOOM_MAX_SPAN = 180;

/**
 * Auto-zoom for a map spec: world view by default; when the selection narrows the points to one region
 * (one country, one territory group...), the projection fits the padded bounding box of those points.
 */
export function fitMapToPoints(spec: VisualizationSpec, table: DataTable, lonColumn = "Longitude", latColumn = "Latitude"): VisualizationSpec {
    const lon = table.columns.findIndex((c) => c.name === lonColumn);
    const lat = table.columns.findIndex((c) => c.name === latColumn);
    const points = table.rows
        .map((row) => [row[lon], row[lat]])
        .filter((p): p is [number, number] => typeof p[0] === "number" && typeof p[1] === "number");
    if (points.length === 0) return spec;
    const lons = points.map((p) => p[0]);
    const lats = points.map((p) => p[1]);
    const [minLon, maxLon, minLat, maxLat] = [Math.min(...lons), Math.max(...lons), Math.min(...lats), Math.max(...lats)];
    if (maxLon - minLon >= ZOOM_MAX_SPAN) return spec;
    const padLon = Math.max((maxLon - minLon) * 0.15, 3);
    const padLat = Math.max((maxLat - minLat) * 0.15, 2);
    const bounds = {
        type: "Feature",
        properties: {},
        geometry: {
            type: "MultiPoint",
            coordinates: [
                [Math.max(minLon - padLon, -180), Math.max(minLat - padLat, -85)],
                [Math.min(maxLon + padLon, 180), Math.min(maxLat + padLat, 85)],
            ],
        },
    };
    const projection = (spec as { projection?: Record<string, unknown> }).projection ?? {};
    return { ...spec, projection: { ...projection, fit: bounds } } as unknown as VisualizationSpec;
}
