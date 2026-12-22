import { expectedRoute, money, type BudgetPosition } from '../lib/budget';

interface Props { position?: BudgetPosition; loading: boolean; error?: string; amount: number; }

export function BudgetPanel({ position, loading, error, amount }: Props) {
  if (error) return <aside className="panel"><p className="error">{error}</p></aside>;
  if (!position) return <aside className="panel muted">{loading ? 'Checking the budget…' : 'Pick a cost center to see its live budget.'}</aside>;

  const { budget, actual, committed, available, fiscalYear } = position;
  const after = available - amount;
  const over = amount > 0 && after < 0;
  const pct = (v: number) => (budget > 0 ? Math.max(0, Math.min(100, (v / budget) * 100)) : 0);
  const route = expectedRoute(amount, available);

  return (
    <aside className={`panel ${loading ? 'stale' : ''}`} aria-live="polite">
      <header className="panel-head">
        <h2>Budget FY{fiscalYear}</h2>
        <span className="live">live</span>
      </header>

      <div className="bar" role="img" aria-label={`Actual ${pct(actual).toFixed(0)}%, committed ${pct(committed).toFixed(0)}%, this request ${pct(amount).toFixed(0)}% of budget`}>
        <span className="seg actual" style={{ width: `${pct(actual)}%` }} />
        <span className="seg committed" style={{ width: `${pct(committed)}%` }} />
        <span className={`seg request ${over ? 'over' : ''}`} style={{ width: `${pct(Math.min(amount, Math.max(available, 0)))}%` }} />
      </div>

      <dl className="figures">
        <dt>Budget</dt><dd>{money(budget)}</dd>
        <dt><i className="dot actual" />Actual spend <small>Power BI</small></dt><dd>{money(actual)}</dd>
        <dt><i className="dot committed" />Committed <small>pending + approved</small></dt><dd>{money(committed)}</dd>
        <dt className="strong">Available now</dt><dd className="strong">{money(available)}</dd>
        <dt><i className="dot request" />This request</dt><dd>{money(amount)}</dd>
        <dt className="strong">Available after</dt><dd className={`strong ${over ? 'neg' : 'pos'}`}>{money(after)}</dd>
      </dl>

      {over && <p className="warn">This request is {money(-after)} over the available budget. It can still be submitted, and the CFO will review it.</p>}

      <div className="route">
        <h3>Expected approvals</h3>
        <ol>{route.map((r) => <li key={r}>{r}</li>)}</ol>
        <p className="hint">The approval flow repeats this check when you submit and makes the final decision.</p>
      </div>
    </aside>
  );
}
