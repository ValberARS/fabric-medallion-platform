import { useMemo } from "react";
import { useManagedInteractionSource } from "@microsoft/fabric-interaction-manager/react";
import { VegaVisual } from "@microsoft/fabric-visuals";
import { DataGrid } from "@microsoft/fabric-datagrid";
import { useThemeContext } from "@/hooks/theme.context";
import { useQueryFactoryTarget } from "@/hooks/use-query-factory-target";
import { TargetFrame } from "@/components/target-frame";
import { fitMapToPoints } from "@/lib/map-fit";
import { cities, countries, countriesAlignment } from "@/queries";

export function GeographyPage() {
    const { theme } = useThemeContext();
    const source = useManagedInteractionSource("geoCountries");
    const countriesResult = useQueryFactoryTarget("geoCountries", countries, {}, countriesAlignment);
    const mapResult = useQueryFactoryTarget("geoMap", cities, {});
    const countryTable = useQueryFactoryTarget("geoCountryTable", countries, {});
    const mapSpec = useMemo(() => ("data" in mapResult ? fitMapToPoints(cities().vegaLiteSpec, mapResult.data) : undefined), [mapResult]);
    return (
        <>
            <TargetFrame status={mapResult.status} error={"error" in mapResult ? mapResult.error : undefined} title="Map" minHeight="min-h-[560px]">
                {"data" in mapResult && (
                    <VegaVisual spec={mapSpec ?? cities().vegaLiteSpec} data={mapResult.data} theme={theme} style={{ height: 560 }}
                        header={{
                            title: "Where the orders ship to",
                            subtitle: "One bubble per ship-to city: size = net sales, colour = country · zooms to the selected country or region · 99.1% of net sales has valid coordinates (8 cities only had placeholder points)",
                        }} />
                )}
            </TargetFrame>
            <div className="grid grid-cols-1 gap-(--grid-gap) lg:grid-cols-12">
                <div className="lg:col-span-5">
                    <TargetFrame status={countriesResult.status} error={"error" in countriesResult ? countriesResult.error : undefined} title="Countries">
                        {"data" in countriesResult && (
                            <VegaVisual spec={countries().vegaLiteSpec} data={countriesResult.data} theme={theme} style={{ height: 340 }}
                                isCrossHighlightActive={countriesResult.isCrossHighlightActive}
                                selections={source.selections} selectableFields={source.selectableFields} onInteraction={source.onInteraction}
                                header={{ title: "Net sales by country", subtitle: "Click a country to filter the map and every page" }} />
                        )}
                        {source.error && <p role="alert" className="text-200 text-destructive">{source.error.message}</p>}
                    </TargetFrame>
                </div>
                <div className="lg:col-span-7">
                    <TargetFrame status={countryTable.status} error={"error" in countryTable ? countryTable.error : undefined} title="Country table">
                        {"data" in countryTable && (
                            <div className="h-[340px]">
                                <DataGrid data={countryTable.data} theme={theme}
                                    header={{ title: "Country scorecard", subtitle: "Growth (one year selected), customers and positivation" }} />
                            </div>
                        )}
                    </TargetFrame>
                </div>
            </div>
        </>
    );
}
