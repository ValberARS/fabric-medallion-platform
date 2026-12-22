import { useEffect, useState } from 'react';
import { Sbi_purchaserequestsService } from '../generated/services/Sbi_purchaserequestsService';
import type { Sbi_purchaserequests } from '../generated/models/Sbi_purchaserequestsModel';
import { LevelLabel, money, Status, StatusLabel, type CostCenter } from '../lib/budget';

type Row = Pick<Sbi_purchaserequests, 'sbi_purchaserequestid' | 'sbi_requestnumber' | 'sbi_name' | 'sbi_amount' | 'sbi_vendor' | 'sbi_status'
  | 'sbi_budgetcheck' | 'sbi_approvallevel' | 'sbi_availableamount' | 'sbi_fiscalyear' | 'sbi_decisioncomment' | '_sbi_costcenter_value' | 'createdon'>;

interface Props { userId?: string; costCenters: CostCenter[]; refreshKey: number; }

const statusClass: Record<number, string> = {
  [Status.Draft]: 'draft', [Status.Submitted]: 'pending', [Status.Pending]: 'pending', [Status.Approved]: 'ok', [Status.Rejected]: 'bad', [Status.Cancelled]: 'draft',
};

export function MyRequests({ userId, costCenters, refreshKey }: Props) {
  const [rows, setRows] = useState<Row[]>();
  const [error, setError] = useState<string>();
  const [busy, setBusy] = useState<string>();

  const [reload, setReload] = useState(0);

  useEffect(() => {
    let cancelled = false;
    Sbi_purchaserequestsService.getAll<Row>({
      select: ['sbi_purchaserequestid', 'sbi_requestnumber', 'sbi_name', 'sbi_amount', 'sbi_vendor', 'sbi_status', 'sbi_budgetcheck',
        'sbi_approvallevel', 'sbi_availableamount', 'sbi_fiscalyear', 'sbi_decisioncomment', '_sbi_costcenter_value', 'createdon'],
      filter: userId ? `_createdby_value eq ${userId}` : undefined,
      orderBy: ['createdon desc'], top: 100,
    }).then((r) => {
      if (cancelled) return;
      if (!r.success) { setError(r.error?.message ?? 'Could not load requests.'); return; }
      setError(undefined);
      setRows(r.data ?? []);
    });
    return () => { cancelled = true; };
  }, [userId, refreshKey, reload]);

  const refresh = () => setReload((n) => n + 1);

  async function setStatus(id: string, status: number) {
    setBusy(id);
    const r = await Sbi_purchaserequestsService.update(id, { sbi_status: status } as Partial<Sbi_purchaserequests>);
    setBusy(undefined);
    if (!r.success) setError(r.error?.message ?? 'Could not update the request.');
    refresh();
  }

  const ccLabel = (id?: string) => costCenters.find((c) => c.sbi_costcenterid === id)?.sbi_code ?? '—';

  return (
    <section className="card">
      <header className="list-head">
        <h2>My requests</h2>
        <button className="secondary" onClick={refresh}>Refresh</button>
      </header>
      {error && <p className="error">{error}</p>}
      {!rows ? <p className="muted">Loading…</p> : rows.length === 0 ? <p className="muted">No requests yet.</p> : (
        <div className="table-wrap">
          <table>
            <thead>
              <tr><th>Request</th><th>Cost center</th><th className="num">Amount</th><th>Status</th><th>Budget check</th><th className="num">Available at submit</th><th>Decisions</th><th /></tr>
            </thead>
            <tbody>
              {rows.map((r) => {
                const status = Number(r.sbi_status);
                return (
                  <tr key={r.sbi_purchaserequestid}>
                    <td><strong>{r.sbi_requestnumber}</strong><br /><span className="sub">{r.sbi_name}</span></td>
                    <td>{ccLabel(r._sbi_costcenter_value)}{r.sbi_fiscalyear ? <span className="sub"> · FY{r.sbi_fiscalyear}</span> : null}</td>
                    <td className="num">{money(r.sbi_amount, 2)}</td>
                    <td><span className={`chip ${statusClass[status] ?? ''}`}>{StatusLabel[status] ?? '—'}</span></td>
                    <td>{r.sbi_budgetcheck === undefined || r.sbi_budgetcheck === null ? '—' : (
                      <span className={Number(r.sbi_budgetcheck) === 612340002 ? 'neg' : 'pos'}>{Number(r.sbi_budgetcheck) === 612340002 ? 'Over budget' : 'Within budget'}</span>)}
                      {r.sbi_approvallevel ? <span className="sub"><br />up to {LevelLabel[Number(r.sbi_approvallevel)]}</span> : null}</td>
                    <td className="num">{money(r.sbi_availableamount)}</td>
                    <td className="sub">{r.sbi_decisioncomment || '—'}</td>
                    <td>{status === Status.Draft && (
                      <button disabled={busy === r.sbi_purchaserequestid} onClick={() => void setStatus(r.sbi_purchaserequestid, Status.Submitted)}>Submit</button>)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
