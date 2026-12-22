//-----------------------------------------------------------------------
// Commercial Sales Pulse: a Fabric app over the "Commercial Sales" semantic model (Direct Lake on the Gold layer).
// Every number comes from the model's own measures through the salesmodel connector (delegated auth: the
// signed-in user's permissions apply). One InteractionManager coordinates every page, like a report:
// the year slicer and the territory, category and country bars filter (and cross-highlight) the rest.
//-----------------------------------------------------------------------

import { useEffect, useState } from "react";
import { InteractionManager } from "@microsoft/fabric-interaction-manager";
import type { InteractionComponent, InteractionConfiguration } from "@microsoft/fabric-interaction-manager";
import {
    InteractionManagerProvider,
    useInteractionManager,
    useManagedInteractionSource,
} from "@microsoft/fabric-interaction-manager/react";
import { DropdownSlicer } from "@microsoft/fabric-slicers";
import type { DataTable, InteractionEvent } from "@microsoft/fabric-visuals-core";
import { BarChart3, Eraser, Globe2, Moon, Package, Sun, Users } from "lucide-react";
import { useThemeContext } from "@/hooks/theme.context";
import { useSemanticModelQuery } from "@/hooks/use-semantic-model-query";
import { toDataTable } from "@/lib/to-data-table";
import { cn } from "@/lib/utils";
import { years } from "@/queries";
import { OverviewPage } from "@/pages/overview";
import { GeographyPage } from "@/pages/geography";
import { CustomersPage } from "@/pages/customers";
import { ProductsPage } from "@/pages/products";

/** The last full year of the sample: every comparison with the previous year needs exactly one year selected. */
const DEFAULT_YEAR = 2013;

const target = (kind: "visual" | "grid"): InteractionComponent => ({ kind, selectableFields: [], canHighlight: false });
const customTarget: InteractionComponent = { kind: "custom", selectableFields: [], sourceEffect: "filter", canFilter: true, canHighlight: false };

const configuration: InteractionConfiguration = {
    semanticModelId: "00000000-0000-0000-0000-000000000004",
    fields: {
        Year: { table: "Date", column: "Year", dataType: "number" },
        TerritoryGroup: { table: "Territory", column: "Territory Group", dataType: "string" },
        Category: { table: "Product", column: "Category", dataType: "string" },
        Country: { table: "Geography", column: "Country", dataType: "string" },
    },
    components: {
        // sources
        year: { kind: "slicer", selectableFields: ["Year"] },
        territory: { kind: "visual", selectableFields: ["TerritoryGroup"], canHighlight: true },
        category: { kind: "visual", selectableFields: ["Category"], canHighlight: true },
        geoCountries: { kind: "visual", selectableFields: ["Country"], canHighlight: true },
        // overview targets
        kpis: customTarget, trend: target("visual"), products: target("grid"),
        insightCountries: customTarget, insightPvm: customTarget, insightAbc: customTarget, insightCustomers: customTarget, insightMix: customTarget,
        // geography, customers, products targets
        geoMap: target("visual"), geoCountryTable: target("grid"),
        custKpis: customTarget, positivationTrend: target("visual"), positivationTerritory: target("visual"), ranking: target("grid"),
        abc: target("visual"), pvm: target("visual"), mixCategory: target("visual"), mixSubcategory: target("grid"),
    },
};

const PAGES = [
    { id: "overview", label: "Overview", icon: BarChart3, render: () => <OverviewPage /> },
    { id: "geography", label: "Geography", icon: Globe2, render: () => <GeographyPage /> },
    { id: "customers", label: "Customers", icon: Users, render: () => <CustomersPage /> },
    { id: "products", label: "Products", icon: Package, render: () => <ProductsPage /> },
] as const;

function App() {
    const [manager] = useState(() => new InteractionManager(configuration));
    const [page, setPage] = useState<(typeof PAGES)[number]["id"]>("overview");
    const current = PAGES.find((p) => p.id === page)!;
    return (
        <InteractionManagerProvider manager={manager}>
            <div className="min-h-screen bg-background text-foreground">
                <div className="mx-auto flex max-w-[1440px] flex-col gap-(--grid-gap) p-6">
                    <Header />
                    <nav aria-label="Pages" className="flex flex-wrap gap-2">
                        {PAGES.map(({ id, label, icon: Icon }) => (
                            <button key={id} type="button" onClick={() => setPage(id)} aria-current={page === id ? "page" : undefined}
                                className={cn("flex items-center gap-2 rounded-full border px-4 py-2 text-300 focus-visible:outline-2 focus-visible:outline-ring",
                                    page === id ? "border-brand bg-brand text-on-brand" : "border-border bg-card hover:bg-accent")}>
                                <Icon className="icon-size-200" aria-hidden="true" />{label}
                            </button>
                        ))}
                    </nav>
                    <main className="flex flex-col gap-(--grid-gap)">{current.render()}</main>
                    <footer className="text-200 text-muted-foreground">
                        Source: Commercial Sales semantic model (Direct Lake on the Gold lakehouse), AdventureWorks sample data, USD.
                        Previous year = the same months of the previous year. Selections apply to every page.
                    </footer>
                </div>
            </div>
        </InteractionManagerProvider>
    );
}

function Header() {
    const { isDark, toggleTheme, theme } = useThemeContext();
    const manager = useInteractionManager();
    const yearSource = useManagedInteractionSource("year");
    const yearsResult = useSemanticModelQuery({ connection: years.connection, query: years.query });
    const yearsTable: DataTable | undefined =
        yearsResult.data?.status === "success" ? toDataTable(yearsResult.data.table, years.columnMetadata) : undefined;
    // The slicer shows what the manager filters by: the app owns its selection so the default year and "clear" stay in sync.
    const [selectedYears, setSelectedYears] = useState<readonly number[] | null>([DEFAULT_YEAR]);
    const { onInteraction } = yearSource;

    useEffect(() => {
        onInteraction([{ action: "select", selections: [{ predicates: [{ type: "set", fieldId: "Year", values: [{ kind: "value", value: DEFAULT_YEAR }] }] }] }]);
    }, [onInteraction]);

    const onYearInteraction = (events: InteractionEvent[]) => {
        const last = events[events.length - 1];
        if (last?.action === "select") {
            const values = last.selections.flatMap((s) => s.predicates.flatMap((p) => (p.type === "set" ? p.values : [])));
            setSelectedYears(values.flatMap((v) => (v.kind === "value" && typeof v.value === "number" ? [v.value] : [])));
        } else {
            setSelectedYears(null);
        }
        onInteraction(events);
    };

    return (
        <header className="flex flex-col gap-4 rounded-xl border border-border bg-card p-5 shadow-sm lg:flex-row lg:items-center lg:justify-between">
            <div className="flex flex-col gap-1">
                <span className="text-200 font-semibold uppercase tracking-wide text-muted-foreground">AdventureWorks · Commercial</span>
                <h1 className="font-page-title text-page-title text-emphasis-foreground">Commercial Sales Pulse</h1>
                <p className="font-page-subtitle text-page-subtitle text-muted-foreground">
                    Live from the Fabric semantic model: sales, geography, customers and product analytics, filtered by your selections.
                </p>
            </div>
            <div className="flex items-end gap-3">
                <div className="w-56">
                    {yearsTable ? (
                        <DropdownSlicer data={yearsTable} column="Year" title="Year" theme={theme} selection={selectedYears} onInteraction={onYearInteraction} />
                    ) : yearsResult.error ? (
                        <p role="alert" className="text-200 text-destructive">Years could not load: {yearsResult.error.message}</p>
                    ) : (
                        <div className="h-16 animate-pulse rounded-lg bg-muted" aria-label="Loading years" />
                    )}
                    {yearSource.error && <p role="alert" className="text-200 text-destructive">{yearSource.error.message}</p>}
                </div>
                <button type="button" onClick={() => { manager.clearAll(); setSelectedYears(null); }}
                    className="flex items-center gap-2 rounded-lg border border-border px-3 py-2 text-300 hover:bg-accent focus-visible:outline-2 focus-visible:outline-ring">
                    <Eraser className="icon-size-200" aria-hidden="true" /> Clear selections
                </button>
                <button type="button" onClick={toggleTheme} aria-label={isDark ? "Switch to light theme" : "Switch to dark theme"}
                    className="rounded-lg border border-border p-2 hover:bg-accent focus-visible:outline-2 focus-visible:outline-ring">
                    {isDark ? <Sun className="icon-size-200" aria-hidden="true" /> : <Moon className="icon-size-200" aria-hidden="true" />}
                </button>
            </div>
        </header>
    );
}

export default App;
