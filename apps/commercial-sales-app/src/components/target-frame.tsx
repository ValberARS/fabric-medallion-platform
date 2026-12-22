import type { ReactNode } from "react";
import { isThrottlingError } from "@/lib/semantic-model-errors";

/** Loading, error and stale-data states shared by every managed target. */
export function TargetFrame({ status, error, title, minHeight = "min-h-48", children }: {
    status: string; error?: Error; title: string; minHeight?: string; children?: ReactNode;
}) {
    if (status === "loading") return <div className={`h-full ${minHeight} animate-pulse rounded-xl bg-muted`} aria-label={`Loading ${title}`} />;
    if (status === "error") {
        return <div role="alert" className="rounded-xl border border-destructive bg-card p-4 text-300 text-destructive">{title} could not load: {error?.message}</div>;
    }
    return (
        <div className="relative h-full">
            {children}
            {status === "refreshing" && <div role="status" className="absolute right-3 top-3 rounded-md bg-muted px-2 py-1 text-200">Updating…</div>}
            {status === "refresh-error" && (
                <div role="alert" className="absolute inset-x-3 bottom-3 rounded-md bg-destructive px-3 py-2 text-200 text-destructive-foreground">
                    {isThrottlingError(error) ? "The update was throttled" : "The update failed"}: showing the previous result, which does not reflect the latest selection.
                </div>
            )}
        </div>
    );
}

/** A card-styled note for states that need a choice from the user (e.g. one year for a comparison). */
export function Note({ children }: { children: ReactNode }) {
    return <div className="flex h-full min-h-32 items-center justify-center rounded-xl border border-dashed border-border bg-card p-6 text-center text-300 text-muted-foreground">{children}</div>;
}
